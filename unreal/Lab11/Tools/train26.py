from pathlib import Path
from carry26 import Carry
from train25 import train

if __name__=='__main__':
    train(Carry,Path(__file__).with_name('actor26.json'),37000,24,'training26.json')
