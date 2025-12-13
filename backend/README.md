### Password Hashing

Passlib is used for password hashing.
Argon2 is used instead of bcrypt due to known bcrypt backend issues on Windows.
Argon2 is OWASP-recommended and supported natively by Passlib.
