"""Native cabinet options. ALWELG CONTOUR, ALLANG INILIT, COIN65."""
from dataclasses import dataclass

DIFFICULTIES=('easy','medium1','medium2','hard')
COINAGES=('1c1c','2c1c','1c2c','free')
BONUS_COINS=('none','1-each-2','1-each-4','2-each-4','1-each-5','1-each-3')
BONUS_RULES=dict(zip(BONUS_COINS,((0,0),(2,1),(4,1),(4,2),(5,1),(3,1))))
LANGUAGES=('english','french','german','spanish')

def adjust_contour(speed,max_shots,nymphs,rim_steps,pulsars_fire,level,difficulty):
    # CONTOUR operates on the signed raw speed byte before TIMES8.
    raw=(speed//8)&255
    if difficulty=='easy':
        # EOR FF; LSR three times; ADC includes carry from last shift.
        comp=raw^255;raw=(raw+(comp>>3)+((comp>>2)&1))&255
        max_shots-=1
        if level<=17:rim_steps-=1
    elif difficulty=='hard':
        # ASR via LSR, ORA E0; ADC includes carry from last shift.
        raw=(raw+((raw>>3)|0xe0)+((raw>>2)&1))&255
        max_shots=min(4,max_shots+1)
        nymphs=(nymphs+(nymphs>>3)+((nymphs>>2)&1))&255
        pulsars_fire=True
    return ((raw-256)*8,max_shots,nymphs,rim_steps,pulsars_fire)

@dataclass
class CoinMeter:
    """COIN65 unit coins, bonus pool and partial credit balance."""
    coinage:str='1c1c'
    right:int=1
    left:int=1
    bonus:str='none'
    units:int=0
    bonus_units:int=0
    bonus_count:int=0
    def insert(self,chute='left'):
        if self.coinage=='free':return 0
        units=self.right if chute=='right' else self.left if chute=='left' else 1
        self.units+=units;self.bonus_count+=units
        threshold,award=BONUS_RULES[self.bonus]
        while threshold and self.bonus_count>=threshold:
            self.bonus_count-=threshold;self.bonus_units+=award
        price=2 if self.coinage=='2c1c' else 1
        result=0
        while self.units+self.bonus_units>=price:
            paid=min(self.units,price);self.units-=paid;self.bonus_units-=price-paid
            result+=2 if self.coinage=='1c2c' else 1
        return result
    def start(self):self.bonus_count=self.bonus_units=0
    def fresh(self):return CoinMeter(self.coinage,self.right,self.left,self.bonus)
