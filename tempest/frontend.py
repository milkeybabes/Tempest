"""Native pygame-ce presentation. Headless mode does not import pygame."""
import argparse,json,time,io
from zipfile import ZipFile, BadZipFile
from xml.etree.ElementTree import ParseError
from pathlib import Path
from .game import Game,DISPLAY_HZ
from .dips import CoinMeter, DIFFICULTIES, COINAGES, BONUS_COINS, LANGUAGES
from .attract import ArcadeSession
from .combat import FirstWave
from .geometry import rgb
from .hud import hud_segments
from .spinner import SpinnerInput, sensitivity, step_sensitivity
from .bezel import DEFAULT_VIEW, read_views, view_index, viewport_transform
ROOT=Path(__file__).resolve().parent.parent
CONFIG=ROOT/'tempest_settings.json'
DEFAULT={'mouse_speed':1.0,'key_speed':8.0,'glow':False,'freeplay':False,'stretch':False,'bezel_on':False,'bezel_view':DEFAULT_VIEW,'lives':3,'bonus':20000,'difficulty':'medium1','coinage':'1c1c','right_coin':1,'left_coin':1,'bonus_coins':'none','minimum':1,'language':'english','cabinet':'upright','rating':'standard'}

def settings():
    try: cfg=DEFAULT|{k:v for k,v in json.loads(CONFIG.read_text()).items() if k in DEFAULT}
    except (OSError,ValueError,TypeError,AttributeError): return DEFAULT.copy()
    try: cfg['mouse_speed']=sensitivity(cfg['mouse_speed'])
    except (ValueError,TypeError): cfg['mouse_speed']=DEFAULT['mouse_speed']
    for k,choices in {'lives':(2,3,4,5),'bonus':tuple(range(0,70001,10000)),'difficulty':DIFFICULTIES,'coinage':COINAGES,'right_coin':(1,4,5,6),'left_coin':(1,2),'bonus_coins':BONUS_COINS,'minimum':(1,2),'language':LANGUAGES,'cabinet':('upright','cocktail'),'rating':('standard','high-score')}.items():
        if cfg[k] not in choices:cfg[k]=DEFAULT[k]
    return cfg

def spinner_arg(value):
    try: return sensitivity(value)
    except (ValueError,TypeError) as exc: raise argparse.ArgumentTypeError(str(exc))

def main(argv=None):
    cfg=settings()
    p=argparse.ArgumentParser(description='Tempest native Python – waves 1–99, one or two players')
    p.add_argument('--death-test',choices=('bullet','capture','fuseball','pulsar','spike'),help='development preview of a player death picture'); p.add_argument('--spikes',action='store_true',help='development preview: wave 4 spike descent'); p.add_argument('--transition',action='store_true',help='development preview: begin the wave 1 to 2 transition'); p.add_argument('--level',type=int); p.add_argument('--preview',action='store_true',help='geometry preview without attract'); p.add_argument('--attract-seed',type=int,help='deterministic demo level selection for development'); p.add_argument('--frames',type=int)
    p.add_argument('--skill-score-unlock',action='store_true',help='enable original optional high-score-based starting-level unlock'); p.add_argument('--highscore-test',action='store_true',help='development: qualifying score and initials entry, no disk writes'); p.add_argument('--combat',action='store_true',help='start combat on waves 1–99 immediately'); p.add_argument('--headless',action='store_true'); p.add_argument('--fire',action='store_true')
    p.add_argument('--lives',type=int,choices=(2,3,4,5),default=cfg['lives']); p.add_argument('--bonus',type=int,choices=(0,10000,20000,30000,40000,50000,60000,70000),default=cfg['bonus'])
    p.add_argument('--difficulty',choices=DIFFICULTIES,default=cfg['difficulty'])
    p.add_argument('--coinage',choices=COINAGES,default=cfg['coinage'],help='coins/credits, or free')
    p.add_argument('--right-coin',type=int,choices=(1,4,5,6),default=cfg['right_coin'])
    p.add_argument('--left-coin',type=int,choices=(1,2),default=cfg['left_coin'])
    p.add_argument('--bonus-coins',choices=BONUS_COINS,default=cfg['bonus_coins'])
    p.add_argument('--minimum',type=int,choices=(1,2),default=cfg['minimum'],help='minimum credits before first start')
    p.add_argument('--language',choices=LANGUAGES,default=cfg['language'])
    p.add_argument('--cabinet',choices=('upright','cocktail'),default=cfg['cabinet'])
    p.add_argument('--rating',choices=('standard','high-score'),default=cfg['rating'])
    p.add_argument('--invincible',action='store_true',help='development only: ignore lethal enemy, bullet and spike collisions')
    p.add_argument('--spin',type=int,default=0,help='headless spinner counts per frame')
    p.add_argument('--window',default=''); p.add_argument('--fullscreen',action='store_true')
    p.add_argument('--freeplay',action=argparse.BooleanOptionalAction,default=None); p.add_argument('--glow',action='store_true',default=cfg['glow'])
    p.add_argument('--stretch',action='store_true',default=cfg['stretch']); p.add_argument('--spinner-sensitivity','--mouse-speed',dest='mouse_speed',type=spinner_arg,default=cfg['mouse_speed'],help='mouse/spinner multiplier (0.25–64; default 1; saved in F2 settings)'); p.add_argument('--key-speed',type=float,default=cfg['key_speed'])
    p.add_argument('--bezel',type=Path,help='optional MAME artwork ZIP or transparent PNG overlay (enables artwork)')
    p.add_argument('--bezel-view',default=cfg['bezel_view'],help='name of a view in the MAME artwork pack')
    p.add_argument('--no-bezel',action='store_true',help='start without artwork, even if saved on')
    p.add_argument("--mute",action="store_true",help="disable audio output")
    a=p.parse_args(argv)
    if a.freeplay is True:a.coinage='free'
    elif a.freeplay is False and a.coinage=='free':a.coinage='1c1c'
    elif a.freeplay is None and cfg['freeplay'] and a.coinage==cfg['coinage'] and a.coinage=='1c1c':a.coinage='free'
    a.freeplay=a.coinage=='free' 
    if a.skill_score_unlock:a.rating='high-score'
    g=Game(a.level or 1,a.freeplay,initial_lives=a.lives,bonus_interval=a.bonus,invincible=a.invincible,difficulty=a.difficulty,minimum=a.minimum,language=a.language,cabinet=a.cabinet,coin_meter=CoinMeter(a.coinage,a.right_coin,a.left_coin,a.bonus_coins))
    if a.combat or (a.level is not None and not a.preview):
        g.begin()
    if a.transition:
        g.set_level(1);g.begin();g.combat.nymphs.clear();g.logic()
    if a.spikes:
        g.set_level(4);g.begin();g.combat.nymphs.clear();g.logic()
    if a.death_test:
        g.invincible=False;g.begin();g.start_death(a.death_test)
    if not (a.combat or a.level is not None or a.preview or a.transition or a.spikes or a.death_test or a.invincible):
        g=ArcadeSession(g,seed=a.attract_seed,score_path=None if a.highscore_test or a.headless else ROOT/'tempest_highscores.json',skill_select=not a.highscore_test,score_unlock=a.rating=='high-score')
        if a.highscore_test:g.game.credits=2;g.start();g.game.combat.score=25000;g.end_game()
    if a.headless:
        for _ in range(a.frames if a.frames is not None else 600): g.spin(a.spin); g.frame(a.fire)
        print(json.dumps({'frames':g.frames,'logic_ticks':g.tick,'invincible':g.invincible,'well':g.well.name,'position':g.position,'shots':len(g.shots),'segments':len(g.segments()),'attract_phase':g.phase if isinstance(g,ArcadeSession) else None,'combat':None if not g.combat else {'status':g.combat.status,'mode':g.mode,'lives':g.lives,'zap_uses':g.combat.zap_uses,'score':g.combat.score,'nymphs':len(g.combat.nymphs),'enemies':len(g.combat.enemies),'enemy_shots':len(g.combat.shots)}})); return
    import pygame
    pygame.mixer.pre_init(44100,-16,1,512)
    pygame.init(); pygame.display.set_caption('Tempest (Atari 1981)')
    desktop=pygame.display.get_desktop_sizes()[0]; h=min(1024,int(desktop[1]*.85)); win=(h*3//4,h)
    pack=a.bezel or ROOT/'artwork'/'tempest.zip'
    views=(); selected=0; bezel=None
    if pack.exists():
        try:
            if pack.suffix.lower()=='.zip':
                views=read_views(pack); selected=view_index(views,a.bezel_view)
            else: bezel=pygame.image.load(str(pack)).convert_alpha() if pygame.display.get_surface() else pygame.image.load(str(pack))
        except (OSError,ValueError,KeyError,BadZipFile,ParseError,pygame.error) as exc:
            print(f'Artwork disabled: {exc}'); views=(); bezel=None
    bezel_on=bool(views or bezel) and not a.no_bezel and bool(a.bezel or cfg['bezel_on'])
    def artwork_window():
        w=min(int(desktop[0]*.9),int(desktop[1]*.85*16/9))
        return max(1,w),max(1,round(w*9/16))
    if a.window: win=tuple(map(int,a.window.lower().split('x')))
    elif bezel_on: win=artwork_window()
    fullscreen=a.fullscreen
    def open_screen(): return pygame.display.set_mode(desktop if fullscreen else win,pygame.FULLSCREEN if fullscreen else pygame.RESIZABLE)
    screen=open_screen(); clock=pygame.time.Clock(); font=pygame.font.Font(None,22)
    capture=True; pygame.event.set_grab(True); pygame.mouse.set_visible(False); pygame.mouse.get_rel()
    paused=False; debug=False; menu=False; running=True; spinner=SpinnerInput(); debt=0.
    art_cache=None; art_key=None; game_surface=None; portrait_win=None
    def load_view():
        nonlocal bezel,art_cache,art_key
        if views:
            with ZipFile(pack) as z:
                bezel=pygame.image.load(io.BytesIO(z.read(views[selected].image)),views[selected].image).convert_alpha()
        elif bezel is not None: bezel=bezel.convert_alpha()
        art_cache=None; art_key=None
    try: load_view()
    except (OSError,KeyError,BadZipFile,pygame.error) as exc:
        print(f'Artwork disabled: {exc}'); bezel_on=False; views=(); bezel=None
    note=''; note_until=0.; last_zap=False
    audio=None
    if not a.mute:
        try:
            from .audio_output import AudioOutput
            audio=AudioOutput(pygame)
        except (ImportError,RuntimeError,pygame.error) as exc:
            print(f'Audio disabled: {exc}')

    def notify(s):
        nonlocal note,note_until
        note=s; note_until=time.monotonic()+2.5
    while running:
        dt=min(.1,clock.tick(120)/1000); wheel=0
        for e in pygame.event.get():
            if e.type==pygame.QUIT: running=False
            elif e.type==pygame.KEYDOWN:
                k=e.key
                if isinstance(g,ArcadeSession) and g.phase in ('initials','skill') and not (paused or menu) and k in (pygame.K_SPACE,pygame.K_LCTRL,pygame.K_RCTRL,pygame.K_LSHIFT,pygame.K_RSHIFT):g.confirm_pending=True
                if k==pygame.K_ESCAPE:
                    if menu: menu=False
                    else: running=False
                elif k==pygame.K_F1: debug=not debug
                elif k==pygame.K_F2: menu=not menu; spinner.reset()
                elif k==pygame.K_F3:
                    g.reset(); debt=0; spinner.reset(); notify('Reset')
                    if audio:audio.reset()
                    if a.death_test:g.begin();g.start_death(a.death_test)
                    if a.highscore_test and isinstance(g,ArcadeSession):g.game.credits=2;g.start();g.game.combat.score=25000;g.end_game()
                elif k==pygame.K_F5: paused=not paused; debt=0; spinner.reset()
                elif k==pygame.K_F10:
                    if bezel is not None:
                        bezel_on=not bezel_on
                        if not fullscreen and not a.window:
                            if bezel_on and screen.get_width()/screen.get_height()<1.3:
                                portrait_win=screen.get_size(); win=artwork_window(); screen=open_screen()
                            elif not bezel_on and portrait_win:
                                win=portrait_win; portrait_win=None; screen=open_screen()
                        notify('Bezel: '+(views[selected].name if views else pack.name) if bezel_on else 'Bezel off')
                    else: notify('No bezel supplied (artwork/tempest.zip or --bezel)')
                elif menu and k==pygame.K_b:
                    if len(views)>1:
                        old=selected; selected=(selected+(-1 if e.mod & pygame.KMOD_SHIFT else 1))%len(views)
                        try: load_view(); notify('Bezel: '+views[selected].name)
                        except (OSError,KeyError,BadZipFile,pygame.error) as exc:
                            selected=old; notify('Unable to load bezel'); print(exc)
                    elif views: notify('Single bezel installed')
                    else: notify('No bezel views available')
                elif k==pygame.K_F11:
                    if not fullscreen: win=screen.get_size()
                    fullscreen=not fullscreen; screen=open_screen()
                elif k==pygame.K_F12:
                    folder=ROOT/'screenshots'; folder.mkdir(exist_ok=True); name=folder/f'tempest_{time.time_ns()}.png'; pygame.image.save(screen,str(name)); notify('Screenshot saved')
                elif k==pygame.K_m: capture=not capture; pygame.event.set_grab(capture); pygame.mouse.set_visible(not capture); pygame.mouse.get_rel()
                elif k==pygame.K_g: a.glow=not a.glow
                elif k in (pygame.K_LEFTBRACKET,pygame.K_RIGHTBRACKET) or (menu and k in (pygame.K_LEFT,pygame.K_RIGHT)):
                    a.mouse_speed=step_sensitivity(a.mouse_speed,1 if k in (pygame.K_RIGHTBRACKET,pygame.K_RIGHT) else -1)
                    spinner.reset(); notify(f'Spinner sensitivity: {a.mouse_speed:g}x')
                elif k in (pygame.K_5,pygame.K_6): g.coin('left' if k==pygame.K_5 else 'right'); notify(f'Credits: {g.credits}')
                elif k in (pygame.K_1,pygame.K_RETURN):
                    if isinstance(g,ArcadeSession) and g.phase=='skill':g.start()
                    else:notify('Game started' if g.start() else 'Insert coin (5)')
                elif k==pygame.K_2:
                    if isinstance(g,ArcadeSession):
                        if g.phase=='skill':g.start(2)
                        else:notify('Two-player game started' if g.start(2) else 'Two credits required (5)')
                    else:notify('Two-player requires normal arcade launch')
                elif k in (pygame.K_PAGEUP,pygame.K_PAGEDOWN) and not (isinstance(g,ArcadeSession) and g.phase in ('boom','initials','handover','player_over','skill')): g.set_level((g.level-1+(1 if k==pygame.K_PAGEUP else -1))%99+1)
                elif menu and k==pygame.K_f:
                    a.freeplay=not a.freeplay; g.freeplay=a.freeplay
                    a.coinage='free' if a.freeplay else '1c1c'
                    meter=g.game.coin_meter if isinstance(g,ArcadeSession) else g.coin_meter
                    meter.coinage=a.coinage; meter.units=meter.bonus_units=meter.bonus_count=0
                elif menu and k==pygame.K_s:
                    try:
                        CONFIG.write_text(json.dumps({'mouse_speed':a.mouse_speed,'key_speed':a.key_speed,'glow':a.glow,'freeplay':a.freeplay,'stretch':a.stretch,'bezel_on':bezel_on,'bezel_view':views[selected].name if views else a.bezel_view,**{k:getattr(a,k) for k in ('lives','bonus','difficulty','coinage','right_coin','left_coin','bonus_coins','minimum','language','cabinet','rating')}},indent=2)); notify('Settings saved')
                    except OSError: notify('Unable to save settings')
            elif e.type==pygame.MOUSEBUTTONDOWN and isinstance(g,ArcadeSession) and g.phase in ('initials','skill') and e.button in (1,3) and not (paused or menu):g.confirm_pending=True
            elif e.type==pygame.MOUSEWHEEL and not (paused or menu): wheel+=e.y
        dx,_=pygame.mouse.get_rel(); keys=pygame.key.get_pressed(); mb=pygame.mouse.get_pressed()
        if not (paused or menu):
            direction=int(keys[pygame.K_RIGHT] or keys[pygame.K_d])-int(keys[pygame.K_LEFT] or keys[pygame.K_a])
            g.spin(spinner.counts(dx=dx if capture and pygame.mouse.get_focused() else 0,wheel=wheel,direction=direction,dt=dt,mouse_speed=a.mouse_speed,key_speed=a.key_speed))
            fire=keys[pygame.K_SPACE] or keys[pygame.K_LCTRL] or keys[pygame.K_RCTRL] or (capture and mb[0])
            zap=keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT] or (capture and mb[2])
            debt+=dt*DISPLAY_HZ
            while debt>=1:
                g.frame(fire,zap); debt-=1
                if audio:audio.push(g.audio_frame)
                if a.frames is not None and g.frames>=a.frames: running=False; break
        if isinstance(g,ArcadeSession) and g.scores.error and g.scores.error!=getattr(g,'_reported_score_error',None):
            g._reported_score_error=g.scores.error;notify('Unable to read/save high scores');print(g.scores.error)
        if audio:
            if paused or menu:audio.suspend()
            else:audio.pump()
        W,H=screen.get_size(); screen.fill((0,0,0))
        layout=bool(bezel_on and views and bezel is not None)
        if layout:
            art_rect,game_rect=views[selected].rectangles(W,H)
        else:
            art_rect=game_rect=(0,0,W,H)
        gx,gy,gw,gh=game_rect
        if layout:
            if game_surface is None or game_surface.get_size()!=(gw,gh): game_surface=pygame.Surface((gw,gh)).convert()
            target=game_surface; target.fill((0,0,0))
        else: target=screen
        sx,sy=viewport_transform(gw,gh,a.stretch,layout)
        flip=-1 if a.cabinet=='cocktail' and isinstance(g,ArcadeSession) and not g.attract and g.player_index==1 else 1
        def point(p): return gw/2+flip*p[0]*sx,gh/2+flip*p[1]*sy
        for s in g.segments()+(g.hud() if isinstance(g,ArcadeSession) else hud_segments(g)):
            col=rgb(s.color,s.intensity); x,y=point(s.a); X,Y=point(s.b)
            if s.a==s.b: pygame.draw.circle(target,col,(round(x),round(y)),max(1,round(sx*.7)))
            else: pygame.draw.aaline(target,col,(x,y),(X,Y))
        if a.glow:
            small=pygame.transform.smoothscale(target,(max(1,gw//12),max(1,gh//12))); target.blit(pygame.transform.smoothscale(small,(gw,gh)),(0,0),special_flags=pygame.BLEND_ADD)
        if bezel_on and bezel is not None:
            key=art_rect[2:]
            if art_key!=key or art_cache is None:
                art_cache=pygame.transform.smoothscale(bezel,key); art_key=key
            if layout and not views[selected].overlay:
                screen.blit(art_cache,art_rect[:2]); screen.blit(target,(gx,gy))
            else:
                if layout: screen.blit(target,(gx,gy))
                screen.blit(art_cache,art_rect[:2])
        def label(s,x,y,col=(155,155,155)): screen.blit(font.render(s,True,col),(x,y))
        if debug or (not isinstance(g,ArcadeSession) and not g.combat):
            label(f'{"COMBAT PREVIEW" if g.combat else "GEOMETRY PREVIEW"}  |  LEVEL {g.level}  {g.well.name.upper()}',12,12)
            label(f'PgUp/PgDn: wells   F1: HUD   Credits: {g.credits}   Tick: {g.tick}',12,34)
            label('Mouse / arrows: spinner   Ctrl / Space: fire   Shift: zap',12,H-46)
            label('F2 settings  F3 reset  F5 pause  F11 full  F12 shot',12,H-24)
        if debug and g.combat:
            label(f'SCORE {g.combat.score:06d}    LIVES {g.lives}   ZAPS {2-g.combat.zap_uses}',12,56,(0,243,0))
            message={'ready':'READY','drop':'WAVE CLEARED','spike_warning':'AVOID SPIKES','gameover':'GAME OVER — 5 then 1','milestone':'WAVE COMPLETE'}.get(g.mode)
            if message:label(message,12,100,(243,243,0))
        if g.invincible: label('INVINCIBLE — TEST MODE',12,H-68,(243,243,0))
        if paused: label('PAUSED',12,60,(243,243,0))
        if time.monotonic()<note_until and (debug or menu or note.startswith(('Spinner sensitivity','Screenshot','No bezel','Bezel','Settings','Unable'))): label(note,12,82,(243,243,0))
        if menu:
            pygame.draw.rect(screen,(15,15,15),(12,110,min(W-24,600),252)); label('SETTINGS',24,122); label(f'Spinner sensitivity: {a.mouse_speed:g}x  (Left / Right)',24,150); label(f'F: Free play {a.freeplay}   G: Glow {a.glow}',24,178); label(f'F10: Bezel {"on" if bezel_on else "off"}' + ('    B / Shift+B: Select' if len(views)>1 else ''),24,206); label(views[selected].name if views else (pack.name if bezel is not None else 'No artwork loaded'),24,234); label(f'DIP: {a.difficulty} | {a.lives} lives | bonus {a.bonus}',24,262); label(f'{a.coinage} | {a.language} | {a.cabinet} | {a.rating}',24,286); label('S: Save JSON    F2/Esc: Close',24,314)
        pygame.display.flip()
    pygame.quit()
