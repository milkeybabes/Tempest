"""Development-only: compare native difficulty params with original CONTOUR."""
from compare_contours import read
from tempest.combat import FirstWave

def main():
    n=0
    for difficulty,option in [('easy',1),('medium1',0),('medium2',3),('hard',2)]:
        for display,contour,rnd in [(i,i,0) for i in range(1,99)]+[(99,i,i-65) for i in range(65,97)]:
            w=FirstWave(level=display,contour_level=contour,difficulty=difficulty);r=read(display,rnd,option)
            for k in ('speed','spiker_speed','shot_speed','fire_delay','max_shots','rim_steps','hit_range','pulsars_fire','nymphs'):
                actual=len(w.nymphs) if k=='nymphs' else getattr(w,k)
                assert actual==r[k],(difficulty,display,contour,k,actual,r[k]);n+=1
    print(n,'difficulty comparisons passed')
if __name__=='__main__':main()
