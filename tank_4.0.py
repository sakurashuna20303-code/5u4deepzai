import pygame, sys, random, math, time

pygame.init()
WIDTH, HEIGHT = 1000, 700
screen = pygame.display.set_mode((WIDTH, HEIGHT))
clock = pygame.time.Clock()

try:
    FONT = pygame.font.SysFont('Arial', 20)
    BIG_FONT = pygame.font.SysFont('Arial', 56, bold=True)
except:
    FONT = pygame.font.SysFont(None, 20)
    BIG_FONT = pygame.font.SysFont(None, 56)

# Colors
WHITE=(255,255,255); BLACK=(0,0,0); RED=(255,0,0); BLUE=(0,0,255)
YELLOW=(255,255,0); CYAN=(0,200,200); GREEN=(0,200,0); ORANGE=(255,150,0)
GRAY=(120,120,120)

title="Tank Fight: Victory Depends on Skill"

MAP_COLORS={"city":(160,160,160),"maze":(0,100,0),"open":(120,180,255),"random":(150,100,200)}

# ----------------- HUD -----------------
def draw_icon(surf,kind,x,y,active=True):
    color=GRAY if not active else {
        "normal":YELLOW,"super":ORANGE,"glue":GREEN,"break":CYAN,"mine":RED,"med":WHITE}[kind]
    if kind=="normal": pygame.draw.circle(surf,color,(x,y),6)
    elif kind=="super": pygame.draw.polygon(surf,color,[(x,y-6),(x+6,y+6),(x-6,y+6)])
    elif kind=="glue": pygame.draw.rect(surf,color,(x-8,y-4,16,8))
    elif kind=="break": pygame.draw.rect(surf,color,(x-6,y-6,12,12),2)
    elif kind=="mine": pygame.draw.circle(surf,color,(x,y),5)
    elif kind=="med":
        pygame.draw.rect(surf,color,(x-7,y-7,14,14))
        pygame.draw.line(surf,RED,(x-5,y),(x+5,y),2)
        pygame.draw.line(surf,RED,(x,y-5),(x,y+5),2)

# ----------------- Obstacles -----------------
class Obstacle:
    def __init__(self,x,y,w,h): self.rect=pygame.Rect(x,y,w,h)
    def draw(self,surf): pygame.draw.rect(surf,(80,80,80),self.rect)

def generate_obstacles(preset):
    obs=[]
    if preset=="city":
        for i in range(4): obs.append(Obstacle(150+i*180,200,80,80))
    elif preset=="maze":
        for i in range(3):
            obs.append(Obstacle(200,100+i*200,20,150))
            obs.append(Obstacle(600,50+i*200,20,150))
    elif preset=="open":
        obs.append(Obstacle(400,300,200,40))
    elif preset=="random":
        for i in range(5):
            w,h=random.randint(60,120),random.randint(40,80)
            x,y=random.randint(100,WIDTH-200),random.randint(100,HEIGHT-200)
            obs.append(Obstacle(x,y,w,h))
    return obs

# ----------------- GlueWall -----------------
class GlueWall:
    def __init__(self,x,y,angle,owner):
        dist=30
        bx=x+math.cos(math.radians(angle))*dist
        by=y+math.sin(math.radians(angle))*dist
        self.x,self.y=bx,by; self.angle=angle; self.owner=owner
        self.spawn=time.time(); self.duration=8
        self.length=60; self.width=12
        self.angle_wall=(angle+90)%360
        self.rect = self.get_rect()
    def update(self): return time.time()-self.spawn<self.duration
    def get_rect(self):
        # Tạo một rect xoay cho glue wall
        rect = pygame.Rect(0, 0, self.length, self.width)
        rect.center = (self.x, self.y)
        return rect
    def collides_with_bullet(self, bullet_x, bullet_y):
        # Kiểm tra va chạm đơn giản với đạn
        rect = self.get_rect()
        # Tính toán góc xoay
        angle_rad = math.radians(self.angle_wall)
        cos_angle = math.cos(angle_rad)
        sin_angle = math.sin(angle_rad)
        
        # Chuyển tọa độ bullet về hệ tọa độ của wall
        dx = bullet_x - self.x
        dy = bullet_y - self.y
        
        # Xoay ngược lại để kiểm tra trong hệ tọa độ của wall
        rotated_dx = dx * cos_angle + dy * sin_angle
        rotated_dy = -dx * sin_angle + dy * cos_angle
        
        # Kiểm tra xem bullet có trong phạm vi của wall không
        return (abs(rotated_dx) < self.length/2 and abs(rotated_dy) < self.width/2)
    def collides_with_tank(self, tank_x, tank_y):
        # Kiểm tra va chạm đơn giản với xe tăng
        rect = self.get_rect()
        # Tính toán góc xoay
        angle_rad = math.radians(self.angle_wall)
        cos_angle = math.cos(angle_rad)
        sin_angle = math.sin(angle_rad)
        
        # Chuyển tọa độ tank về hệ tọa độ của wall
        dx = tank_x - self.x
        dy = tank_y - self.y
        
        # Xoay ngược lại để kiểm tra trong hệ tọa độ của wall
        rotated_dx = dx * cos_angle + dy * sin_angle
        rotated_dy = -dx * sin_angle + dy * cos_angle
        
        # Kiểm tra xem tank có trong phạm vi của wall không (thêm một chút margin)
        return (abs(rotated_dx) < self.length/2 + 15 and abs(rotated_dy) < self.width/2 + 15)
    def draw(self,surf):
        rect=pygame.Surface((self.length,self.width),pygame.SRCALPHA)
        rect.fill((0,255,0,180))
        rot=pygame.transform.rotate(rect,-self.angle_wall)
        surf.blit(rot,rot.get_rect(center=(self.x,self.y)))

# ----------------- SupplyDrop -----------------
class SupplyDrop:
    def __init__(self,x,y,kind):
        self.x=x; self.y=y; self.kind=kind
        self.spawn=time.time(); self.duration=15
    def update(self): return time.time()-self.spawn<self.duration
    def draw(self,surf):
        color={"speed":YELLOW,"reload":CYAN,"heal":GREEN}[self.kind]
        pygame.draw.rect(surf,color,(self.x-12,self.y-12,24,24))
        pygame.draw.rect(surf,WHITE,(self.x-12,self.y-12,24,24),2)

# ----------------- Shockwave -----------------
class Shockwave:
    def __init__(self,x,y): self.x=x; self.y=y; self.r=10; self.active=True
    def draw(self,surf):
        if not self.active: return
        pygame.draw.circle(surf,CYAN,(int(self.x),int(self.y)),int(self.r),2)
        self.r+=3
        if self.r>120: self.active=False

# ----------------- Bullet -----------------
class Bullet:
    def __init__(self,x,y,angle,owner,kind):
        self.x=x; self.y=y; self.angle=angle; self.owner=owner; self.kind=kind
        self.speed=8 if kind=="normal" else 12
    def update(self,tanks,walls,mines,obstacles):
        self.x+=math.cos(math.radians(self.angle))*self.speed
        self.y+=math.sin(math.radians(self.angle))*self.speed
        if self.x<0 or self.x>WIDTH or self.y<0 or self.y>HEIGHT: return False
        
        # Kiểm tra va chạm với obstacles
        for o in obstacles:
            if o.rect.collidepoint(self.x,self.y): return False
            
        # Kiểm tra va chạm với glue walls
        for w in walls:
            if w.collides_with_bullet(self.x, self.y):
                # Đạn phá keo có thể phá hủy glue walls
                if self.kind == "break":
                    walls.remove(w)
                return False
            
        # Kiểm tra va chạm với tanks
        for t in tanks:
            if t is self.owner: continue
            if abs(self.x-t.x)<20 and abs(self.y-t.y)<20:
                if self.kind=="normal": 
                    t.lives-=1
                elif self.kind=="super": 
                    t.lives-=2
                elif self.kind=="break":
                    # Đạn phá keo gây sát thương 2 máu
                    t.lives-=2
                return False
        return True
    def draw(self,surf):
        color=YELLOW if self.kind=="normal" else (ORANGE if self.kind=="super" else CYAN)
        pygame.draw.circle(surf,color,(int(self.x),int(self.y)),5)

# ----------------- Mine -----------------
class Mine:
    def __init__(self,x,y,owner): self.x=x; self.y=y; self.owner=owner; self.spawn=time.time()
    def update(self,tanks,shockwaves):
        for t in tanks:
            if t is self.owner: continue
            if math.hypot(t.x-self.x,t.y-self.y)<30:
                shockwaves.append(Shockwave(self.x,self.y)); t.lives-=5; return False
        return time.time()-self.spawn<30
    def draw(self,surf): pygame.draw.circle(surf,RED,(int(self.x),int(self.y)),8)

# ----------------- Tank -----------------
class Tank:
    def __init__(self,x,y,name,controls,color):
        self.x=x; self.y=y; self.angle=0; self.speed=3; self.name=name; self.color=color
        self.lives=20; self.max_lives=20; self.controls=controls
        self.ammo=10; self.super_ammo=5; self.break_ammo=1; self.glue_ammo=5; self.medkit=3; self.mine_count=3
        now=time.time()
        self.last_normal_reload=now; self.last_super_reload=now; self.last_break_reload=now
        self.last_glue_reload=now; self.last_medkit=now; self.last_mine_reload=now
        self.speed_boost=0; self.reload_boost=0; self.reload_factor=1.0
        self.charging=False; self.charge_start=0
        # Thêm biến để theo dõi trạng thái phím
        self.key_states = {
            "glue": False,
            "med": False,
            "brk": False,
            "mine": False
        }
    def collides(self,nx,ny,obstacles,walls):
        if nx<20 or nx>WIDTH-20 or ny<20 or ny>HEIGHT-20: return True
        for o in obstacles:
            if o.rect.collidepoint(nx,ny): return True
        # Kiểm tra va chạm với glue walls
        for w in walls:
            if w.collides_with_tank(nx, ny): return True
        return False
    def update(self,bullets,walls,mines,shockwaves,obstacles):
        keys=pygame.key.get_pressed()
        (up,down,fire,rotL,rotR,glue,med,brk,mine)=self.controls
        
        if keys[rotL]: self.angle=(self.angle-3)%360
        if keys[rotR]: self.angle=(self.angle+3)%360
        dx=math.cos(math.radians(self.angle))*self.speed
        dy=math.sin(math.radians(self.angle))*self.speed
        if keys[up] and not self.collides(self.x+dx,self.y+dy,obstacles,walls): self.x+=dx; self.y+=dy
        if keys[down] and not self.collides(self.x-dx,self.y-dy,obstacles,walls): self.x-=dx; self.y-=dy
        
        if keys[fire]:
            if not self.charging: self.charging=True; self.charge_start=time.time()
        else:
            if self.charging:
                hold=time.time()-self.charge_start
                # Giảm thời gian nhấn giữ để bắn đạn siêu cấp xuống 3 giây
                if hold>=2 and self.super_ammo>0:  # Thay đổi từ 3 giây xuống 2 giây
                    bullets.append(Bullet(self.x,self.y,self.angle,self,"super")); self.super_ammo-=1
                    rx=-math.cos(math.radians(self.angle))*200; ry=-math.sin(math.radians(self.angle))*200
                elif hold<2 and self.ammo>0:  # Thay đổi từ 3 giây xuống 2 giây
                    bullets.append(Bullet(self.x,self.y,self.angle,self,"normal")); self.ammo-=1
                    rx=-math.cos(math.radians(self.angle))*100; ry=-math.sin(math.radians(self.angle))*100
                else: rx=ry=0
                if not self.collides(self.x+rx,self.y+ry,obstacles,walls): self.x+=rx; self.y+=ry
                self.charging=False
        
        # Kiểm tra các phím vật phẩm - chỉ kích hoạt một lần khi nhấn
        if keys[glue] and not self.key_states["glue"] and self.glue_ammo>0:
            walls.append(GlueWall(self.x,self.y,self.angle,self)); self.glue_ammo-=1
            self.key_states["glue"] = True
        elif not keys[glue]:
            self.key_states["glue"] = False
            
        if keys[med] and not self.key_states["med"] and self.medkit>0: 
            self.lives=self.max_lives; self.medkit-=1
            self.key_states["med"] = True
        elif not keys[med]:
            self.key_states["med"] = False
            
        if keys[brk] and not self.key_states["brk"] and self.break_ammo>0: 
            bullets.append(Bullet(self.x,self.y,self.angle,self,"break")); self.break_ammo-=1
            self.key_states["brk"] = True
        elif not keys[brk]:
            self.key_states["brk"] = False
            
        if keys[mine] and not self.key_states["mine"] and self.mine_count>0: 
            mines.append(Mine(self.x,self.y,self)); self.mine_count-=1
            self.key_states["mine"] = True
        elif not keys[mine]:
            self.key_states["mine"] = False
            
        now=time.time()
        if now-self.last_normal_reload>=3*self.reload_factor and self.ammo<10: self.ammo+=1; self.last_normal_reload=now
        if now-self.last_super_reload>=5*self.reload_factor and self.super_ammo<5: self.super_ammo+=1; self.last_super_reload=now
        if now-self.last_glue_reload>=5*self.reload_factor and self.glue_ammo<5: self.glue_ammo+=1; self.last_glue_reload=now
        if now-self.last_break_reload>=10*self.reload_factor and self.break_ammo<1: self.break_ammo+=1; self.last_break_reload=now
        if now-self.last_mine_reload>=30*self.reload_factor and self.mine_count<3: self.mine_count+=1; self.last_mine_reload=now
        if now-self.last_medkit>=30*self.reload_factor and self.medkit<3: self.medkit+=1; self.last_medkit=now
        if self.speed_boost and time.time()-self.speed_boost>10: self.speed=3; self.speed_boost=0
        if self.reload_boost and time.time()-self.reload_boost>10: self.reload_factor=1; self.reload_boost=0
    def apply_supply(self,kind):
        if kind=="speed": self.speed=6; self.speed_boost=time.time()
        elif kind=="reload": self.reload_factor=0.5; self.reload_boost=time.time()
        elif kind=="heal": self.lives=self.max_lives
    def draw(self,surf,index):
        rect=pygame.Rect(self.x-15,self.y-15,30,30); pygame.draw.rect(surf,self.color,rect)
        endx=self.x+math.cos(math.radians(self.angle))*40; endy=self.y+math.sin(math.radians(self.angle))*40
        pygame.draw.line(surf,BLACK,(self.x,self.y),(endx,endy),6)
        if self.charging:
            hold=time.time()-self.charge_start; pct=min(hold/2,1)  # Thay đổi từ 3 giây xuống 2 giây
            bx,by=self.x-22,self.y-44; pygame.draw.rect(surf,WHITE,(bx,by,44,7),1)
            pygame.draw.rect(surf,(255,150+int(100*pct),50+int(200*pct)),(bx+1,by+1,int(44*pct)-2,5))
        hp_pct=max(self.lives,0)/self.max_lives
        bx,by=self.x-22,self.y-56; pygame.draw.rect(surf,WHITE,(bx,by,44,7),1)
        pygame.draw.rect(surf,(255-int(255*hp_pct),int(255*hp_pct),0),(bx+1,by+1,int(44*hp_pct)-2,5))
        icons=[("normal",self.ammo),("super",self.super_ammo),("glue",self.glue_ammo),
               ("break",self.break_ammo),("mine",self.mine_count),("med",self.medkit)]
        base=20 if index==0 else WIDTH-280; y=70
        for i,(k,q) in enumerate(icons):
            draw_icon(surf,k,base+i*40,y,active=q>0)
            surf.blit(FONT.render(str(q),1,WHITE),(base+i*40+10,y-8))

# ----------------- Map draw -----------------
def draw_map_background(surf,preset):
    surf.fill(MAP_COLORS[preset])
    if preset=="city":
        for i in range(0,WIDTH,100):
            for j in range(0,HEIGHT,100): pygame.draw.rect(surf,(100,100,100),(i+20,j+20,60,60))
    elif preset=="maze":
        for i in range(0,WIDTH,80): pygame.draw.line(surf,WHITE,(i,0),(i,HEIGHT),2)
        for j in range(0,HEIGHT,80): pygame.draw.line(surf,WHITE,(0,j),(WIDTH,j),2)
    elif preset=="open":
        for _ in range(5): x,y=random.randint(0,WIDTH-60),random.randint(0,HEIGHT//2); pygame.draw.ellipse(surf,WHITE,(x,y,80,40))
    elif preset=="random":
        for _ in range(40):
            x,y=random.randint(0,WIDTH),random.randint(0,HEIGHT); r=random.randint(5,20)
            color=(200+random.randint(-30,30),100+random.randint(-30,30),200+random.randint(-30,30))
            pygame.draw.circle(surf,color,(x,y),r)

# ----------------- Start screen -----------------
def start_screen():
    presets=["city","maze","open","random"]; sel=3
    while True:
        screen.fill(BLACK)
        screen.blit(BIG_FONT.render(title,1,(255,200,50)),(200,60))
        screen.blit(FONT.render("SPACE=Start | 1-4=Select | ESC=Quit",1,WHITE),(300,HEIGHT-40))
        for i,p in enumerate(presets):
            r=pygame.Rect(120+i*200,200,160,120)
            pygame.draw.rect(screen,MAP_COLORS[p],r); pygame.draw.rect(screen,WHITE,r,2)
            if i==sel: pygame.draw.rect(screen,YELLOW,r,3)
            screen.blit(FONT.render(p.upper(),1,WHITE),(r.centerx-20,r.bottom+5))
        pygame.display.flip(); clock.tick(60)
        for e in pygame.event.get():
            if e.type==pygame.QUIT: pygame.quit(); sys.exit()
            if e.type==pygame.KEYDOWN:
                if e.key==pygame.K_SPACE: return presets[sel]
                if e.key in [pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4]: sel=int(e.unicode)-1
                if e.key==pygame.K_ESCAPE: pygame.quit(); sys.exit()

# ----------------- Game Over Screen -----------------
def game_over_screen(winner_name):
    while True:
        screen.fill(BLACK)
        
        # Hiển thị thông báo người thắng cuộc
        if winner_name:
            msg = f"{winner_name} Wins!"
            text = BIG_FONT.render(msg, True, WHITE)
            screen.blit(text, (WIDTH//2 - text.get_width()//2, HEIGHT//2 - 100))
        else:
            msg = "Draw!"
            text = BIG_FONT.render(msg, True, WHITE)
            screen.blit(text, (WIDTH//2 - text.get_width()//2, HEIGHT//2 - 100))
        
        # Vẽ nút chơi lại
        replay_button = pygame.Rect(WIDTH//2 - 100, HEIGHT//2, 200, 60)
        pygame.draw.rect(screen, GREEN, replay_button)
        pygame.draw.rect(screen, WHITE, replay_button, 2)
        
        replay_text = FONT.render("Play Again", True, BLACK)
        screen.blit(replay_text, (WIDTH//2 - replay_text.get_width()//2, HEIGHT//2 + 20))
        
        # Vẽ nút thoát
        quit_button = pygame.Rect(WIDTH//2 - 100, HEIGHT//2 + 80, 200, 60)
        pygame.draw.rect(screen, RED, quit_button)
        pygame.draw.rect(screen, WHITE, quit_button, 2)
        
        quit_text = FONT.render("Quit", True, BLACK)
        screen.blit(quit_text, (WIDTH//2 - quit_text.get_width()//2, HEIGHT//2 + 100))
        
        pygame.display.flip()
        
        for e in pygame.event.get():
            if e.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if e.type == pygame.MOUSEBUTTONDOWN:
                mouse_pos = pygame.mouse.get_pos()
                if replay_button.collidepoint(mouse_pos):
                    return True  # Chơi lại
                if quit_button.collidepoint(mouse_pos):
                    pygame.quit()
                    sys.exit()
            if e.type == pygame.KEYDOWN:
                if e.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()

# ----------------- Main -----------------
def main():
    while True:
        preset = start_screen()
        tank1_controls=(pygame.K_w,pygame.K_s,pygame.K_SPACE,pygame.K_a,pygame.K_d,pygame.K_1,pygame.K_2,pygame.K_3,pygame.K_4)
        tank2_controls=(pygame.K_UP,pygame.K_DOWN,pygame.K_RETURN,pygame.K_LEFT,pygame.K_RIGHT,pygame.K_KP1,pygame.K_KP2,pygame.K_KP3,pygame.K_KP4)
        tanks=[Tank(200,200,"P1",tank1_controls,BLUE),Tank(800,500,"P2",tank2_controls,RED)]
        bullets=[]; walls=[]; mines=[]; shock=[]; drops=[]
        last_drop=time.time(); obstacles=generate_obstacles(preset)
        run=True
        
        while run:
            dt=clock.tick(60)/1000
            for e in pygame.event.get():
                if e.type==pygame.QUIT: run=False
                if e.type==pygame.KEYDOWN and e.key==pygame.K_ESCAPE: run=False
            
            if time.time()-last_drop>20: 
                drops.append(SupplyDrop(random.randint(60,WIDTH-60),random.randint(60,HEIGHT-60),random.choice(["speed","reload","heal"]))); 
                last_drop=time.time()
            
            for t in tanks: t.update(bullets,walls,mines,shock,obstacles)
            bullets=[b for b in bullets if b.update(tanks,walls,mines,obstacles)]
            walls=[w for w in walls if w.update()]; mines=[m for m in mines if m.update(tanks,shock)]
            shock=[s for s in shock if s.active]; drops=[d for d in drops if d.update()]
            
            for d in list(drops):
                for t in tanks:
                    if abs(t.x - d.x) < 25 and abs(t.y - d.y) < 25:
                        t.apply_supply(d.kind)
                        if d in drops: drops.remove(d)
                        break

            # Kiểm tra thắng thua
            alive=[t for t in tanks if t.lives>0]
            if len(alive)<=1:
                # Vẽ màn hình kết thúc
                draw_map_background(screen,preset)
                for o in obstacles: o.draw(screen)
                for d in drops: d.draw(screen)
                for w in walls: w.draw(screen)
                for m in mines: m.draw(screen)
                for b in bullets: b.draw(screen)
                for s in shock: s.draw(screen)
                for i,t in enumerate(tanks):
                    if t.lives>0: t.draw(screen,i)
                
                pygame.display.flip()
                pygame.time.wait(1000)
                
                # Hiển thị màn hình kết thúc và kiểm tra lựa chọn
                winner_name = alive[0].name if alive else None
                play_again = game_over_screen(winner_name)
                
                if play_again:
                    break  # Thoát vòng lặp game hiện tại và bắt đầu game mới
                else:
                    run = False
                    break

            # Vẽ map nền
            draw_map_background(screen,preset)

            # Vẽ obstacles
            for o in obstacles: o.draw(screen)

            # Vẽ supply drops
            for d in drops: d.draw(screen)

            # Vẽ tất cả object
            for w in walls: w.draw(screen)
            for m in mines: m.draw(screen)
            for b in bullets: b.draw(screen)
            for s in shock: s.draw(screen)
            for i,t in enumerate(tanks):
                if t.lives>0: t.draw(screen,i)

            pygame.display.flip()

        if not run:
            break

    pygame.quit()
    sys.exit()

if __name__=="__main__":
    main()
