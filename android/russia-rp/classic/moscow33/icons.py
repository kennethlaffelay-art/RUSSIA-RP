from PIL import Image, ImageDraw

# Each key is the filename read by libGame's RadarBlipSpriteFilenames, each value
# matches either reBR's map_icons table or its BusinessMapIcon / pickup creation.
SLOTS = {
    "ammugun":(6,"shops"), "bigsmoke":(8,"hotel"), "cesarviapando":(13,"dealers"),
    "bulldozer":(11,"jobs"), "diner":(17,"food"), "emmetgun":(18,"government"),
    "enemyattack":(19,"government"), "hostpital":(22,"hospital"), "mafiacasino":(25,"casino"),
    "modgarage":(27,"service"), "police":(30,"police"), "propertyg":(31,"property_sale"),
    "propertyr":(32,"property_owned"), "school":(36,"driving_school"), "thetruth":(40,"service"),
    "torenoranch":(42,"stations"), "tshirt":(45,"shops"), "woozie":(46,"recruitment"),
    "zero":(47,"fuel"), "datedisco":(48,"nightclub"), "datefood":(50,"shops"),
    "truck":(51,"jobs"), "cash":(52,"banks"), "flag":(53,"event"), "impound":(55,"vehicle_control"),
    "gangy":(60,"gangs"), "gangn":(61,"gangs"), "gangg":(62,"gangs")
}
EXTRA = [("hospital","Больницы"),("police","Правоохранительные органы"),
         ("media","Телерадиокомпания"),("hotel","Гостиницы")]


def atlas(entries, original):
    sheet=Image.new("RGBA",(512,64*((len(entries)+len(EXTRA)+7)//8)))
    sheet.paste(original)
    images={}
    for i,entry in enumerate(entries):
        images[entry["key"]]=sheet.crop(((i%8)*64,(i//8)*64,(i%8+1)*64,(i//8+1)*64))
    for key,label in EXTRA:
        entries.append(dict(key=key,label=label))
    for key in ("government","hospital","police","media","hotel","shops","food","vehicle_control"):
        s=4
        im=Image.new("RGBA",(64*s,64*s))
        d=ImageDraw.Draw(im)
        def poly(points,fill):
            d.polygon([(int(x*s),int(y*s)) for x,y in points],fill=fill)
        def box(coords,fill):
            d.rectangle(tuple(v*s for v in coords),fill=fill)
        def line(points,color,w):
            d.line([(x*s,y*s) for x,y in points],fill=color,width=w*s,joint="curve")
        def ellipse(coords,color):
            d.ellipse(tuple(v*s for v in coords),fill=color)
        white="#fcfcff";dark="#151822";blue="#2484dc"
        if key=="vehicle_control":
            ellipse((6,1,58,49),blue);poly([(7,31),(57,31),(32,63)],blue)
            poly([(16,26),(21,16),(40,16),(47,26),(48,36),(15,36)],white)
            poly([(22,25),(25,19),(37,19),(40,25)],dark)
            box((17,34,21,39),white);box((42,34,46,39),white)
        elif key=="government":
            poly([(4,22),(32,6),(60,22)],white)
            for x in (12,24,36,48):box((x,25,x+5,47),white)
            box((8,50,56,54),white);box((4,55,60,59),white)
        elif key=="hospital":
            poly([(25,8),(39,8),(39,24),(56,24),(56,38),(39,38),(39,55),(25,55),(25,38),(8,38),(8,24),(25,24)],"#f38c89")
        elif key=="police":
            poly([(9,14),(32,6),(55,14),(53,36),(45,49),(32,58),(19,49),(11,36)],"#8db8e6")
            poly([(32,16),(36,26),(47,27),(38,34),(41,44),(32,38),(23,44),(26,34),(17,27),(28,26)],white)
        elif key=="shops":
            poly([(5,24),(59,24),(51,54),(13,54)],white)
            line([(15,26),(26,11)],white,5);line([(49,26),(38,11)],white,5)
            for x in (22,31,40):box((x-1,32,x+2,45),dark)
        elif key=="food":
            for x in (11,18,25):line([(x,8),(x,23)],white,4)
            line([(11,21),(12,27),(18,30),(24,27),(25,21)],white,4)
            line([(18,28),(18,55)],white,5)
            poly([(49,7),(49,55),(44,55),(44,32),(36,32),(38,20),(42,11)],white)
        elif key=="media":
            line([(12,52),(32,13),(52,52)],white,5);line([(20,38),(44,38)],white,4)
            ellipse((25,6,39,20),"#e49b62")
        else:
            box((8,6,56,57),white);box((26,43,38,57),dark)
            for x in (16,29,42):
                for y in (13,25):box((x,y,x+5,y+6),dark)
        # Outline keeps the symbol legible over both roads and white snow.
        from PIL import ImageFilter
        outline=Image.new("RGBA",im.size,dark);outline.putalpha(im.getchannel("A").filter(ImageFilter.MaxFilter(15)))
        outline.alpha_composite(im)
        images[key]=outline.resize((64,64),Image.Resampling.LANCZOS)
    for i,entry in enumerate(entries):
        sheet.paste(images[entry["key"]],((i%8)*64,(i//8)*64))
    return sheet,images
