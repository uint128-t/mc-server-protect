from .protocol import *
from .nbt import *
import time
import threading
class VirtualServer:
    def __init__(self,conn):
        self.conn = conn
        self.address = None
        self.port = None
        self.remote = ()
        self.username = None
        # Keep Alive loop
        threading.Thread(target=self.keep_alive,daemon=True).start()
        threading.Thread(target=self.run_main,daemon=True).start()
        threading.Thread(target=self.reader,daemon=True).start()
        
    def callback(self,plen,pid):
        raise NotImplementedError
    def main(self):
        raise NotImplementedError
    def run_main(self):
        try:
            self.main()
        except OSError:
            pass
    
    def keep_alive(self):
        try:
            while True:
                self.send_packet(0x26,write_long(5))
                time.sleep(2)
        except:
            return
    def reader(self):
        try:
            while True:
                pcklen = read_varint(self.conn)
                pckid = read_varint(self.conn)
                self.callback(pcklen,pckid)
        except OSError:
            return

    def send_packet(self,pkid,ct):
        with PACKET_LOCK:
            send_packet(self.conn,pkid,ct)

    def send_chat(self,nbt):
        chat_message = (
            w_u8(TAG_Compound) +
            nbt+
            w_u8(TAG_End)
        )
        self.send_packet(0x6c,chat_message+write_boolean(False))
    def set_inventory_item(self,slot,count,id):
        inventory_data = (
            b"\x00" + # Window ID (0 for player inventory)
            write_varint(0) + # State ID (can be 0 for simplicity)
            write_short(slot) + # Slot Number
            write_varint(count) + # Item Count
            write_varint(id) + # Item ID
            write_varint(0) + # Components to Add
            write_varint(0) # Components to Remove
        )
        self.send_packet(0x15,inventory_data)
    def summon(self,id,type,x,y,z,pt,yw,hy,vx,vy,vz):
        entity_data = (
            write_varint(id) + # Entity ID
            write_long(id)*2 + # UUID
            write_varint(type) + # Entity Type: Pig
            write_double(x) + # X
            write_double(y) + # Y
            write_double(z) + # Z
            int.to_bytes(pt,1) + # Pitch
            int.to_bytes(yw,1) + # Yaw
            int.to_bytes(hy,1) + # Head Yaw
            write_varint(0) + # Data
            int.to_bytes(vx,2) + # Velocity X
            int.to_bytes(vy,2) + # Velocity Y
            int.to_bytes(vz,2) # Velocity Z
        )
        self.send_packet(0x01,entity_data)
    def teleport(self,x,y,z,vx,vy,vz,yw,pt):
        position_data = (
            write_double(x) + # x
            write_double(y) + # y
            write_double(z) + # z
            write_float(yw) + # yaw
            write_float(pt) + # pitch
            b"\x00" + # flags
            write_varint(0) # teleport id
        )
        self.send_packet(0x40,position_data)
    def damage(self,eid,tp,cid,did,x,y,z):
        damage_data = (
            write_varint(eid) +
            write_varint(tp) +
            write_varint(cid) +
            write_varint(did) +
            write_boolean(True) +
            write_double(x) +
            write_double(y) +
            write_double(z)
        )
        self.send_packet(0x1a,damage_data)