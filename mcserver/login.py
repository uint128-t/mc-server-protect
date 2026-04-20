import heapq
import threading
import time
import hashlib

password_hashes = {}
with open("passwords.txt","r") as f:
    for line in f:
        user,hash = line.strip().split(":")
        password_hashes[user] = hash

def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()

logins = {}
def ip_logged_in(address):
    return address in logins
def user_logged_in(address,user):
    return logins.get(address) == user

def delay_logout(address,delay):
    time.sleep(delay)
    logins.pop(address, None)

def login(user,password,address):
    # Simplified login logic - replace with actual authentication
    if password_hashes.get(user) == hash_password(password):
        logins[address] = user
        print(f"User {user} logged in from {address}")
        threading.Thread(target=delay_logout,args=(address,5),daemon=True).start() # Auto logout after 5 seconds
        return True
    return False
