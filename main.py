from mcserver import login, server,vserv,protocol
from mcserver.nbt import *

import random
import time

class ClientHandler(vserv.VirtualServer):
    def main(self):
        # Change Abilities
        ability_data = b"\x0a"+protocol.write_float(0.05)+protocol.write_float(0)
        self.send_packet(0x38,ability_data)

        self.summon(2,95,1,400,2,0,40,40,0,0,0)          
        self.summon(3,149,-1,400,2,0,40,40,0,0,0)          

        self.send_chat(nbt_string("text","Welcome. Type \"help\" for a list of commands.")+nbt_string("color","green"))
        self.send_chat(nbt_string("text","Type \"login <password>\" to log in")+nbt_string("color","blue"))
        time.sleep(2)
        while True:
            time.sleep(1)
    def command_help(self,args):
        self.send_chat(nbt_string("text","Available commands:")+nbt_string("color","yellow"))
        cmds = []
        for fn in dir(self):
            if fn.startswith("command_"):
                cmds.append(fn[8:])
        self.send_chat(nbt_string("text",", ".join(cmds)))
    def command_demo(self,args):
        demoid=0
        if len(args)>1:
            demoid = int(args[1])
        self.send_packet(0x22,b"\x05"+protocol.write_float(demoid))

    def command_randomize(self,args):
        for i in range(64):
            self.set_inventory_item(i,random.randint(65,2147483647),random.randint(1,1000))
    def command_info(self,args):
        self.send_chat(nbt_string("text","It's just you and me here")+nbt_string("color","red"))
    def command_damage(self,args):
        self.damage(1,1,0,0,0,0,0)
    def command_tickle(self,args):
        for i in range(500):
            self.damage(1,1,0,0,0,0,0)
            time.sleep(0.01)
    def command_kill(self,args):
        self.send_packet(0x5d,protocol.write_float(0)+protocol.write_varint(0)+protocol.write_float(0))
        self.send_packet(0x3c,protocol.write_varint(1)+w_u8(TAG_String)+w_nbt_string_bytes("It's over for you"))
    def command_crash(self,args):
        self.teleport(0,-2147483648,0,0,-1000,0,0,0)
        # Change Abilities
        ability_data = b"\x00"+protocol.write_float(0.05)+protocol.write_float(0)
        self.send_packet(0x38,ability_data)
    def command_login(self,args):
        if login.login(self.username," ".join(args[1:]),self.remote[0]):
            self.send_packet(0x73,protocol.write_string(self.address)+protocol.write_varint(self.port))
        else:
            disconnect_packet = (
                w_u8(TAG_Compound) +
                nbt_string("text","Login failed: Username or password incorrect")+
                nbt_string("color","red")+
                w_u8(TAG_End)
            )
            self.send_packet(0x1d,disconnect_packet)
            self.conn.close()
    def command_give(self,args):
        if len(args)!=3 or not args[1].isdigit() or not args[2].isdigit():
            self.send_chat(nbt_string("text","Usage: give <id> <count>"))
            return
        self.set_inventory_item(0,int(args[2]),int(args[1]))
    def chat_callback(self,msg:str):
        cmd = list(filter(lambda x:x,msg.split()))
        if f"command_{cmd[0].lower()}" in dir(self):
            self.__getattribute__(f"command_{cmd[0].lower()}")(cmd)

    def callback(self,plen,pid):
        if pid==0x06:
            msg = protocol.read_string(self.conn)
            protocol.read_fully(self.conn,plen-len(protocol.write_varint(pid))-len(protocol.write_string(msg)))
            print("Chat message:",msg)
            self.chat_callback(msg)
        elif pid==0x04:
            cmd = protocol.read_string(self.conn)
            print("Invoke command:",cmd)
            self.chat_callback(cmd)
        else:
            protocol.read_fully(self.conn,plen-len(protocol.write_varint(pid)))


server.run(ClientHandler,25565)