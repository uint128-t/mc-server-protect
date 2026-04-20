from .protocol import *
from .nbt import *

def iterate_registry():
    for reg,con in registry_data.items():
        content = write_string(reg)+write_varint(len(con))
        for key in con:
            content += write_string(key)+b"\x00"
        yield content

registry_data = {
    "minecraft:cat_variant":["minecraft:black"],
    "minecraft:chicken_variant":["minecraft:temperate"],
    "minecraft:cow_variant":["minecraft:temperate"],
    "minecraft:frog_variant":["minecraft:temperate"],
    "minecraft:painting_variant":["minecraft:backyard"],
    "minecraft:pig_variant":["minecraft:temperate"],
    "minecraft:wolf_sound_variant":["minecraft:classic"],
    "minecraft:wolf_variant":["minecraft:ashen"],
    "minecraft:dimension_type":["minecraft:the_end"],
    "minecraft:damage_type":list(map(str.strip,open("mcserver/damage.txt").readlines())),
    "minecraft:worldgen/biome":["minecraft:plains","minecraft:snowy_taiga"],
}
