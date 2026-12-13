import socket
import ssl
import json
import secrets
import os
from datetime import datetime, timezone

def start_ransom_server(host='localhost', port=8443):
    # 1. Generate Random Password (The "Secret")
    secret_password = secrets.token_urlsafe(32)
    
    print(f"[SERVER] Key generated: {secret_password}")

    # 2. Setup MySQL Connection and Store the Key
    try:
        import mysql.connector
        
        conn = mysql.connector.connect(
            host='localhost',
            user='root',
            password='Nignigboy123',
            database='ransom_db'
        )
        
        cursor = conn.cursor()
        
        # Create table if not exists
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS encryption_keys (
                id INT AUTO_INCREMENT PRIMARY KEY,
                password VARCHAR(255) NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Insert the generated key
        cursor.execute('''
            INSERT INTO encryption_keys (password) VALUES (%s)
        ''', (secret_password,))
        
        conn.commit()
        print(f"[SERVER] Key stored in MySQL database.")

    except mysql.connector.Error as e:
        print(f"[SERVER] Database error: {e}")
        # Fallback to JSON if DB fails
        key_file_path = 'encryption_key.json'
        with open(key_file_path, 'w') as f:
            json.dump({"password": secret_password}, f)
        print(f"[SERVER] Falling back to JSON storage.")

    finally:
        cursor.close()
        conn.close()

    # 3. Generate self-signed certificate for local dev (only on first run)
    cert_dir = os.path.join(os.getcwd(), 'ssl_certs')
    if not os.path.exists(cert_dir):
        os.makedirs(cert_dir)
    
    cert_file = os.path.join(cert_dir, 'server.crt')
    key_file = os.path.join(cert_dir, 'server.key')
    
    try:
        from cryptography import x509
        from cryptography.x509.oid import NameOID
        from cryptography.hazmat.backends import default_backend
        from cryptography.hazmat.primitives import hashes, serialization
        from cryptography.hazmat.primitives.asymmetric import rsa
        
        # Generate private key
        private_key = rsa.generate_private_key(
            public_exponent=65537,
            key_size=2048,
            backend=default_backend()
        )
        
        # Create self-signed certificate
        subject = issuer = x509.Name([
            x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
            x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "CA"),
            x509.NameAttribute(NameOID.LOCALITY_NAME, "San Francisco"),
            x509.NameAttribute(NameOID.ORGANIZATION_NAME, "RansomSim"),
        ])
        
        now = datetime.now(timezone.utc)
        
        cert = (x509.CertificateBuilder()
                .subject_name(subject)
                .issuer_name(issuer)
                .public_key(private_key.public_key())
                .serial_number(x509.random_serial_number())
                .not_valid_before(now)
                .not_valid_after(now.replace(year=now.year + 1))
                .add_extension(
                    x509.SubjectAlternativeName([x509.DNSName(host)]),
                    critical=False,
                )
                .sign(private_key, hashes.SHA256(), default_backend()))
        
        # Write cert and key files
        with open(cert_file, 'wb') as f:
            f.write(cert.public_bytes(serialization.Encoding.PEM))
        with open(key_file, 'wb') as f:
            f.write(private_key.private_bytes(
                encoding=serialization.Encoding.PEM,
                format=serialization.PrivateFormat.TraditionalOpenSSL,
                encryption_algorithm=serialization.NoEncryption()
            ))
        
    except ImportError:
        print("[SERVER] Warning: Using minimal SSL context without cert")

    # 4. Setup SSL Context with certificate
    context = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    context.load_cert_chain(certfile=cert_file, keyfile=key_file)
    context.check_hostname = False
    context.verify_mode = ssl.CERT_NONE
    
    server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    
    # Bind and listen on the raw socket first
    server_socket.bind((host, port))
    server_socket.listen(5)
    
    print(f"[SERVER] Listening on {host}:{port}")
    
    while True:
        try:
            # Accept connection on raw socket
            client_raw, addr = server_socket.accept()
            
            # Wrap the accepted socket in SSL (server-side)
            with context.wrap_socket(client_raw, server_side=True) as encrypted_socket:
                print(f"[SERVER] Connection established with {addr[0]}")
                
                # Send the password securely via SSL socket
                message = json.dumps({"password": secret_password})
                encrypted_socket.sendall(message.encode('utf-8'))
                
        except KeyboardInterrupt:
            break

if __name__ == "__main__":
    start_ransom_server()
