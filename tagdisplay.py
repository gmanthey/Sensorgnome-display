import json
import sys
from systemd import journal
import select
from dataclasses import dataclass
from logging import getLogger
from time import time
from rpi_lcd import LCD


logger = getLogger('tag_finder')

@dataclass 
class Pulse():
    time : float
    strength : float
    frequency: float
    noise: float

@dataclass 
class Tag:
    tagID : int
    gaps : "list[float]"
    period : float

    def __str__(self) -> str:
        return str(self.tagID)

@dataclass
class Detection:
    tag : Tag
    time : float
    strength : float


class Output:
    def __init__(self, **kwargs) -> None:
        pass
    
    def write(self, tags : "list[Detection]", now : float) -> None:
        raise NotImplemented
    
    def update(self, now : float) -> None:
        pass
    
    def __call__(self, tag : Detection) -> None:
        self.write(tag)
        
    def close(self):
        pass

class AccumulatingOutput(Output):
    def __init__(self, max_display_time = 30, **kwargs) -> None:
        super().__init__(**kwargs)
        self.tags : "dict[int,Detection]" = {}
        self.max_time = max_display_time * 1000 # in ms
        
    def update(self, now: float) -> None:
        needs_update = False
        new_tags = {}
        
        for tag in self.tags:
            if (now - self.tags[tag].time) <= self.tags[tag].tag.period * 3:
                new_tags[tag] = self.tags[tag]
        
        if len(new_tags) > 0 or len(self.tags) > 0:
            self.tags = new_tags
            self.write(sorted(self.tags.values(), key=lambda x: x.time, reverse=True), now)
    
    def write(self, tags : "list[Detection]", now: float) -> None:
        raise NotImplemented

    def __call__(self, tag: Detection) -> None:
        self.tags[tag.tag.tagID] = tag

        self.write(sorted(self.tags.values(), key=lambda x: x.time, reverse=True), max([x.time for x in self.tags.values()]))

class Display:
    def write(self, text, row):
        raise NotImplemented
    
    def turn_off(self):
        pass
    
    def clear(self):
        pass

class LcdI2C(Display):
    def __init__(self, i2c_address = 0x3f, **kwargs) -> None:
        super().__init__()
        
        self.device = LCD(address = i2c_address)
        
    def write(self, text, row):
        self.device.backlight(True)
        self.device.text(text, row + 1)
        
    def turn_off(self):
        self.device.backlight(False)
        
    def clear(self):
        self.device.clear()

class DisplayText(AccumulatingOutput):
    def __init__(self, device, rows, columns, **kwargs) -> None:
        super().__init__(**kwargs)
        
        self.rows = rows
        self.columns = columns
        
        self.tags_per_row = columns // 8
        
        device = device.replace('-', '_')
        class_name = ''.join([x.title() for x in device.split('_')])
        self.device : Display = LcdI2C(**kwargs)
        
        self.device.write('Welcome', 0)
        self.device.turn_off()
        
    def write(self, tags: "list[Detection]", now : float) -> None:
        self.device.clear()
        if not tags:
            self.device.write('nothing there...', 0)
            self.device.turn_off()
            return
        for row in range(0, self.rows, 2):
            curr_tags = tags[row//2 * self.tags_per_row:(row//2 + 1) * self.tags_per_row]
            if not curr_tags:
                return
            id_text = '|'.join([f'{t.tag.tagID:>4} {int(t.tag.period - (((now - t.time)) % t.tag.period)):>2d}' for t in curr_tags])
            logger.debug(curr_tags[0].tag.period)
            strength_text = '|'.join([f'{t.strength:>5.2g}  ' if (now - t.time) < t.tag.period else f'NA{int((now - t.time) // t.tag.period)}    ' for t in curr_tags])
            self.device.write(id_text, row)
            self.device.write(strength_text, row+1)

def parse_sg_control_msg(msg):
    if not msg.startswith('Lotek tag: '):
        return 

    msg = msg[11:].strip()
    
    # L1,1760965029.5255,TestTags#732@150.1:40,3.07,0.407,-18,2.04,-33.8,731,6,2.91e-07,-9.92e-05,150.1
    
    data = msg.split(',')
    
    time = float(data[1])
    tagdata = data[2]
    
    project, tagdata = tagdata.split('#')
    tagid, tagdata = tagdata.split('@')
    freq, tagrepeat = tagdata.split(':')
    tagrepeat = float(tagrepeat)
    tagid = int(tagid)
    
    strength = float(data[5])
    
    tag = Tag(tagid, [], tagrepeat)
    detection = Detection(tag, time, strength)
    
    return detection
    

def main(config):
    j = journal.Reader()
    j.log_level(journal.LOG_INFO)

    j.add_match(_SYSTEMD_UNIT="sg-control.service")

    j.seek_tail()
    j.get_previous()

    p = select.poll()
    p.register(j, j.get_events())
    
    output = DisplayText('i2clcd', config['rows'], config['columns'], i2c_address = int(config['i2caddress'], 0))

    while True:
        _ = p.poll(1000)
        
        output.update(time())
        
        if j.process() != journal.APPEND:
            continue
        
        for entry in j:
            if entry['MESSAGE'].startswith('Lotek tag:'):
                detection = parse_sg_control_msg(entry['MESSAGE'])
                    
                output(detection)
                
if __name__ == '__main__':
    if len(sys.argv) != 2:
        print(f'Usage: {sys.argv[0]} config.json')
        
    config = json.load(open(sys.argv[1], 'r'))
    
    main(config)