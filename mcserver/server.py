from .protocol import *
from .registry import iterate_registry
from .nbt import *
from .vserv import *
from . import login

import socket
import struct

with open("mcserver/statusping.json","r") as r:
    status_ping = r.read()

def answer_serverping(conn):
    pklen = read_varint(conn)
    pkid = read_varint(conn)
    if pkid==0x00:
        send_packet(conn,0x00,write_string(status_ping))
        wait_for_packet_id(conn,0x01)
    send_packet(conn,0x01,read_fully(conn,8))

def handle_client(conn, addr, vserv):
    try:
        conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        # Read handshake
        length = read_varint(conn)
        packet_id = read_varint(conn)
        if packet_id != 0x00:
            conn.close()
            return
        # handshake packet structure: protocol version, server addr, port, next state
        protocol_version = read_varint(conn)
        server_address = read_string(conn)
        server_port = struct.unpack(">H", read_fully(conn, 2))[0]
        next_state = read_varint(conn)
        if next_state == 1: # Server Ping
            answer_serverping(conn)
            conn.close()
            return
        print(f"Handshake: version={protocol_version}, address={server_address}, port={server_port}, state={next_state}")
        
        # Read Login Start packet
        length = read_varint(conn)
        packet_id = read_varint(conn)
        if packet_id != 0x00:
            conn.close()
            return
        username = read_string(conn)
        # Get Client UUID
        cuuid = read_fully(conn,16)
        # Offline mode: create UUID from username
        offline_uuid = b"\x01"*16
        print(f"Login as: {username}")

        # Send Login Success (packet 0x02)
        # UUID and username as strings
        login_success_data = offline_uuid + write_string(username) + write_varint(0)
        if protocol_version==767:
            # Field "Strict Error Handling"
            login_success_data += write_boolean(False)
        send_packet(conn, 0x02, login_success_data)

        # Read Login Acknowledgement
        length = read_varint(conn)
        packet_id = read_varint(conn)
        if packet_id != 0x03:
            print("client did not acknowledge login")
            conn.close()
            return
        print("Client acknowledged login")

        # Serverbound Plugin Message: Send Brand
        send_packet(conn,0x01,write_string("minecraft:brand")+write_string("garbage"))
        
        # Send Known Packs
        packs = write_varint(1)+write_string("minecraft")+write_string("core")+write_string("1.21.1")
        send_packet(conn,0x0E,packs)


        # Receive Client Packs
        wait_for_packet_id(conn,0x07)
        packn = read_varint(conn)
        print(f"Client has {packn} packs:")
        for i in range(packn):
            namesp = read_string(conn)
            packid = read_string(conn)
            ver = read_string(conn)
            print(f"    Pack {namesp}:{packid} for {ver}")

        # Send Registry Data
        for content in iterate_registry():
            send_packet(conn,0x07,content)

        # Finish Configuration
        send_packet(conn,0x03,b"")
        # Wait for Client
        length = read_varint(conn)
        packet_id = read_varint(conn)
        if packet_id != 0x03:
            print("client did not finish config")
            conn.close()
            return
        print("Client finished configuration")
        
        # Send Login (play) packet
        login_play = (
            write_int(1) +  # Entity ID
            write_boolean(True) + # Is Hardcore
            write_varint(1) + # Number of Dimensions
                write_string("minecraft:the_end") + # Dimension Name
            write_varint(20) + # Max Players
            write_varint(10) + # Render Distance
            write_varint(6) + # Simulation Distance
            write_boolean(False) + # Reduced Debug Info
            write_boolean(True) + # Enable Respawn Screen
            write_boolean(False) + # Do Limited Crafting
            write_varint(0) + # Dimension Type
            write_string("minecraft:the_end") + # Dimension Name
            write_long(0) + # Hashed World Seed
            b"\x00" + # Game Mode
            b"\xff" + # Previous Game Mode
            write_boolean(False) + # Is Debug
            write_boolean(False) + # Is Flat
            write_boolean(False) + # Has Death Location
            write_varint(0) + # Portal Cooldown
            # write_varint(0) + # Sea Level
            write_boolean(False) # Enforces Secure Chat
        )
        send_packet(conn, 0x2B, login_play)

        # send position
        position_data = (
            write_double(0) + # x
            write_double(400) + # y
            write_double(0) + # z
            write_float(0) + # yaw
            write_float(0) + # pitch
            b"\x00" + # flags
            write_varint(0) # teleport id
        )
        send_packet(conn,0x40,position_data)

        # Wait for Client to confirm teleportation
        wait_for_packet_id(conn,0)
        if read_varint(conn) != 0:
            print("wrong teleport id?")
            return
        
        # Send Game Event (start waiting for level chunks)
        send_packet(conn,0x22,b"\x0d"+write_float(0))
        vs = vserv(conn)
        vs.address = server_address
        vs.port = server_port
        vs.remote = addr
        vs.username = username

    except Exception as e:
        pass

def client2serv(client,server):
    try:
        packlen = read_varint(client)
        packid = read_varint(client)
        assert packid==0x00
        protocol_version = read_varint(client)
        server_address = read_string(client)
        server_port = struct.unpack(">H", read_fully(client, 2))[0]
        next_state = read_varint(client)
        response = (
            write_varint(protocol_version) +
            write_string(server_address) +
            struct.pack(">H", server_port) +
            write_varint(2) # Force login even if transferring
        )
        if next_state == 1: # Server Ping
            answer_serverping(client)
            print("Answered server ping from proxy")
            raise Exception
        send_packet(server,packid,response)
        packlen = read_varint(client)
        packid = read_varint(client)
        username = read_string(client)
        ct=read_fully(client,packlen-len(write_varint(packid))-len(write_string(username)))
        if login.user_logged_in(client.getpeername()[0],username):
            send_packet(server,packid,write_string(username)+ct)
            print(f"Proxying {username}")
            unidirectional_proxy(client,server)
        else:
            print("ERROR: USERNAME CHANGED")
            raise Exception
    except:
        client.close()
        server.close()
        return

def unidirectional_proxy(src,dst):
    try:
        while True:
            data = src.recv(4096)
            if not data:
                break
            dst.sendall(data)
    except:
        src.close()
        dst.close()
        return
    
def proxy_client(conn):
    conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    proxy = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    proxy.connect(("127.0.0.1",25564))
    proxy.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
    threading.Thread(target=client2serv,args=(conn,proxy),daemon=True).start()
    threading.Thread(target=unidirectional_proxy,args=(proxy,conn),daemon=True).start()

def run(ch,port):
    HOST = "0.0.0.0"

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        s.bind((HOST, port))
        s.listen()
        print(f"Server listening on port {HOST}:{port}")
        while True:
            conn, addr = s.accept()
            print(f"Request from {addr}")
            if login.ip_logged_in(addr[0]):
                proxy_client(conn)
            else:
                handle_client(conn,addr,ch)