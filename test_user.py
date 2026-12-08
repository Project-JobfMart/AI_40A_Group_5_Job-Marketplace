from app.models.user import User

# A User object hashes the password - the plain text is never stored
user = User(name="Ali", email="Ali@Example.com", password="secret123")

print(user.email)                           # emails are saved in lowercase
print(user.password_hash != "secret123")    # True: only the hash is kept
print(user.check_password("secret123"))     # True
print(user.check_password("wrong-pass"))    # False
