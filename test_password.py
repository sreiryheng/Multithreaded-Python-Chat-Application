from getpass import getpass
from server import validate_user

username = input("Username: ")
password = getpass("Password: ")

# Test the password the user entered
result = validate_user(username, password)

if result:
    print("Correct password. Login allowed.")
else:
    print("Incorrect password. Login denied.")