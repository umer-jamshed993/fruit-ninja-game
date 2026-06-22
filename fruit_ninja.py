import pygame
import random
import math
import time
import io
import struct
from array import array

WIDTH, HEIGHT = 900, 600
FPS = 60

pygame.mixer.pre_init(44100, -16, 2, 512)
pygame.init()
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Fruit Ninja - Pygame")
clock = pygame.time.Clock()

def make_gradient(surf, top_color, bottom_color):
    w, h = surf.get_size()
    for y in range(h):
        t = y / (h - 1)
        color = [int(top_color[i] * (1 - t) + bottom_color[i] * t) for i in range(3)]
        pygame.draw.line(surf, color, (0, y), (w, y))

def wav_sine(freq=440, duration=0.2, volume=0.5, samplerate=44100):
    n_samples = int(duration * samplerate)
    data = array('h')
    amplitude = int(32767 * volume)
    for i in range(n_samples):
        t = i / samplerate
        sample = int(amplitude * math.sin(2 * math.pi * freq * t))
        data.append(sample)
        data.append(sample)
    buf = io.BytesIO()
    buf.write(b'RIFF')
    buf.write(struct.pack('<I', 36 + n_samples * 4))
    buf.write(b'WAVEfmt ')
    buf.write(struct.pack('<I', 16))
    buf.write(struct.pack('<H', 1))
    buf.write(struct.pack('<H', 2))
    buf.write(struct.pack('<I', samplerate))
    buf.write(struct.pack('<I', samplerate * 4))
    buf.write(struct.pack('<H', 4))
    buf.write(struct.pack('<H', 16))
    buf.write(b'data')
    buf.write(struct.pack('<I', n_samples * 4))
    buf.write(data.tobytes())
    buf.seek(0)
    try:
        return pygame.mixer.Sound(file=buf)
    except Exception:
        return None

slice_sound = wav_sine(1200, 0.08, 0.2)
explosion_sound = wav_sine(80, 0.4, 0.5)
music_sound = wav_sine(220, 2.0, 0.08)
if music_sound:
    music_sound.play(loops=-1)

FONT = pygame.font.SysFont("Segoe UI", 28)
SCORE_FONT = pygame.font.SysFont("Segoe UI", 36, bold=True)

class Particle:
    def __init__(self, pos, vel, color, radius, life=0.8):
        self.pos = list(pos)
        self.vel = list(vel)
        self.color = color
        self.radius = radius
        self.life = life
        self.age = 0

    def update(self, dt):
        self.age += dt
        self.pos[0] += self.vel[0] * dt
        self.pos[1] += self.vel[1] * dt
        self.vel[1] += 800 * dt

    def draw(self, surf):
        a = max(0, 1 - self.age / self.life)
        if a <= 0:
            return
        col = (int(self.color[0] * a), int(self.color[1] * a), int(self.color[2] * a))
        pygame.draw.circle(surf, col, (int(self.pos[0]), int(self.pos[1])), max(1, int(self.radius * a)))

class Fruit:
    TYPES = [
        ("watermelon", (100, 200, 100), '\U0001f349'),
        ("apple", (220, 50, 50), '\U0001f34e'),
        ("orange", (255, 140, 0), '\U0001f34a'),
        ("banana", (255, 230, 80), '\U0001f34c'),
        ("pineapple", (240, 200, 80), '\U0001f34d')
    ]

    def __init__(self, x=None, kind=None, golden=False):
        self.kind = kind if kind is not None else random.choice(Fruit.TYPES)[0]
        self.color = next(c for (n, c, e) in Fruit.TYPES if n == self.kind)
        self.emoji = next(e for (n, c, e) in Fruit.TYPES if n == self.kind)
        self.golden = golden
        if golden:
            self.color = (255, 215, 0)
        self.radius = 28 if not golden else 34
        self.x = WIDTH * 0.2 + (random.random() * 0.6 * WIDTH) if x is None else x
        self.y = HEIGHT + random.randint(10, 80)
        self.vx = random.uniform(-100, 100)
        self.vy = random.uniform(-900, -600)
        self.alive = True
        self.sliced = False
        self.parts = []
        self.launched = False

    def update(self, dt):
        if self.sliced:
            for p in self.parts:
                p.update(dt)
            return
        self.vy += 900 * dt
        self.x += self.vx * dt
        self.y += self.vy * dt
        if not self.launched and self.y < HEIGHT - 50:
            self.launched = True

    def draw(self, surf):
        if self.sliced:
            for p in self.parts:
                p.draw(surf)
            return
        pygame.draw.circle(surf, (30,30,30), (int(self.x), int(self.y)), self.radius+2)
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), self.radius)
        pygame.draw.circle(surf, (255,255,255), (int(self.x-self.radius*0.3), int(self.y-self.radius*0.3)), int(self.radius*0.2))
        try:
            txtsurf = FONT.render(self.emoji, True, (0,0,0))
            surf.blit(txtsurf, (self.x - txtsurf.get_width()/2, self.y - txtsurf.get_height()/2))
        except Exception:
            pass

    def slice(self, blade_vel):
        if self.sliced:
            return []
        self.sliced = True
        parts = []
        angle = math.atan2(blade_vel[1], blade_vel[0])
        for side in (-1, 1):
            vel = [blade_vel[0]*0.3 + math.cos(angle + side*0.8)*200 + random.uniform(-50,50),
                   blade_vel[1]*0.3 + math.sin(angle + side*0.8)*200 - 100]
            part = Particle((self.x, self.y), vel, self.color, self.radius*0.7, life=1.2)
            parts.append(part)
        juice = []
        for i in range(18 if not self.golden else 36):
            a = random.uniform(0, math.pi*2)
            speed = random.uniform(120, 380)
            vel = [math.cos(a)*speed, math.sin(a)*speed]
            color = (255, 255, 255) if self.golden else self.color
            juice.append(Particle((self.x, self.y), vel, color, random.uniform(2,5), life=0.9))
        self.parts = parts + juice
        return self.parts

    def off_screen(self):
        return self.y - self.radius > HEIGHT + 50

    def collides_with_segment(self, p1, p2):
        x0, y0 = self.x, self.y
        x1, y1 = p1
        x2, y2 = p2
        dx = x2 - x1
        dy = y2 - y1
        if dx == 0 and dy == 0:
            return math.hypot(x0-x1, y0-y1) <= self.radius
        t = ((x0-x1)*dx + (y0-y1)*dy) / (dx*dx + dy*dy)
        t = max(0, min(1, t))
        px = x1 + t*dx
        py = y1 + t*dy
        return math.hypot(x0-px, y0-py) <= self.radius

class Bomb(Fruit):
    def __init__(self):
        super().__init__()
        self.kind = 'bomb'
        self.color = (50, 50, 60)
        self.emoji = '\U0001f4a3'
        self.radius = 26

    def draw(self, surf):
        if self.sliced:
            for p in self.parts:
                p.draw(surf)
            return
        pygame.draw.circle(surf, (20,20,20), (int(self.x), int(self.y)), self.radius+3)
        pygame.draw.circle(surf, self.color, (int(self.x), int(self.y)), self.radius)
        fx = int(self.x + self.radius*0.7)
        fy = int(self.y - self.radius*0.8)
        pygame.draw.line(surf, (255,140,0), (fx, fy), (fx+6, fy-8), 3)
        try:
            txtsurf = FONT.render(self.emoji, True, (255,255,255))
            surf.blit(txtsurf, (self.x - txtsurf.get_width()/2, self.y - txtsurf.get_height()/2))
        except Exception:
            pass

class Blade:
    def __init__(self):
        self.points = []
        self.max_len = 12
        self.width = 6
        self.time = 0

    def update(self, pos, dt):
        self.time += dt
        if pos is None:
            self.points.clear()
            return
        self.points.append((pos[0], pos[1], time.time()))
        while len(self.points) > self.max_len:
            self.points.pop(0)

    def draw(self, surf):
        if len(self.points) < 2:
            return
        pts = [(p[0], p[1]) for p in self.points]
        for i in range(len(pts)-1):
            a = i / max(1, len(pts)-2)
            pygame.draw.line(surf, (255,255,255), pts[i], pts[i+1], int(self.width*(1-a)+1))

    def recent_segment(self):
        if len(self.points) < 2:
            return None
        return (self.points[-2][0:2], self.points[-1][0:2],
                (self.points[-1][0]-self.points[-2][0], self.points[-1][1]-self.points[-2][1]))

class Game:
    def __init__(self):
        self.running = True
        self.fruits = []
        self.particles = []
        self.blade = Blade()
        self.spawn_timer = 0
        self.spawn_interval = 0.7
        self.score = 0
        self.lives = 10
        self.last_slice_time = 0
        self.combo_count = 0
        self.combo_window = 0.3
        self.game_over = False
        self.game_over_timer = 0

    def spawn(self):
        if random.random() < 0.08:
            self.fruits.append(Bomb())
        else:
            golden = random.random() < 0.03
            f = Fruit(golden=golden)
            self.fruits.append(f)

    def update(self, dt):
        if self.game_over:
            self.game_over_timer += dt
            return
        self.spawn_timer += dt
        if self.spawn_timer > self.spawn_interval:
            self.spawn_timer = 0
            self.spawn()
            self.spawn_interval = random.uniform(0.4, 1.1)

        mouse_pos = pygame.mouse.get_pos()
        mouse_pressed = pygame.mouse.get_pressed()[0]
        self.blade.update(mouse_pos if mouse_pressed else None, dt)

        for f in list(self.fruits):
            f.update(dt)
            if not f.sliced and f.y > HEIGHT + 30 and not isinstance(f, Bomb) and getattr(f, 'launched', False):
                self.fruits.remove(f)
                self.lives -= 1
                if self.lives <= 0:
                    self.end_game()
            elif f.off_screen():
                if f in self.fruits:
                    self.fruits.remove(f)

        for p in list(self.particles):
            p.update(dt)
            if p.age > p.life:
                self.particles.remove(p)

        seg = self.blade.recent_segment()
        if seg:
            p1, p2, vel = seg
            sliced_now = []
            for f in list(self.fruits):
                if f.sliced:
                    continue
                if f.collides_with_segment(p1, p2):
                    sliced_now.append(f)
            if sliced_now:
                now = time.time()
                if now - self.last_slice_time <= self.combo_window:
                    self.combo_count += len(sliced_now)
                else:
                    self.combo_count = len(sliced_now)
                self.last_slice_time = now
                for f in sliced_now:
                    if isinstance(f, Bomb):
                        if explosion_sound:
                            explosion_sound.play()
                        f.slice(vel)
                        self.end_game()
                        return
                    parts = f.slice(vel)
                    self.particles.extend(parts)
                    base = 50 if f.golden else 10
                    multiplier = min(self.combo_count, 3)
                    score_add = base * (multiplier if multiplier > 0 else 1)
                    if self.combo_count == 2:
                        score_add = base * 2
                    elif self.combo_count >= 3:
                        score_add = base * 3
                    self.score += score_add
                    if slice_sound:
                        slice_sound.play()
                    if f in self.fruits:
                        self.fruits.remove(f)

    def draw_ui(self, surf):
        score_s = SCORE_FONT.render(f"Score: {self.score}", True, (255,255,255))
        surf.blit(score_s, (16, 12))
        for i in range(self.lives):
            x = WIDTH - 16 - (i+1) * 36
            y = 12
            pygame.draw.circle(surf, (200,50,50), (x+18, y+18), 14)
            txt = FONT.render('\U0001f34e', True, (255,255,255))
            surf.blit(txt, (x+6, y+2))
        if time.time() - self.last_slice_time < self.combo_window:
            c = self.combo_count
            if c > 1:
                combo_s = FONT.render(f"Combo x{min(c,3)}", True, (255, 220, 0))
                surf.blit(combo_s, (16, 56))

    def end_game(self):
        self.game_over = True
        self.game_over_timer = 0

    def restart(self):
        self.__init__()

    def draw(self, surf):
        bg = pygame.Surface((WIDTH, HEIGHT))
        make_gradient(bg, (8,10,18), (24,28,38))
        surf.blit(bg, (0,0))
        for i in range(30):
            pygame.draw.circle(surf, (20,20,40), (i*37 % WIDTH, (i*91) % HEIGHT), 1)

        for f in self.fruits:
            f.draw(surf)
        for p in self.particles:
            p.draw(surf)
        self.blade.draw(surf)
        self.draw_ui(surf)

        if self.game_over:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill((0,0,0,180))
            surf.blit(overlay, (0,0))
            go_s = SCORE_FONT.render("Game Over", True, (255,255,255))
            surf.blit(go_s, (WIDTH//2 - go_s.get_width()//2, HEIGHT//2 - 60))
            score_s = FONT.render(f"Final Score: {self.score}", True, (255,255,255))
            surf.blit(score_s, (WIDTH//2 - score_s.get_width()//2, HEIGHT//2))
            instr = FONT.render("Click to restart", True, (200,200,200))
            surf.blit(instr, (WIDTH//2 - instr.get_width()//2, HEIGHT//2 + 40))


def main():
    game = Game()
    running = True
    while running:
        dt = clock.tick(FPS) / 1000.0
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.MOUSEBUTTONDOWN and game.game_over:
                game.restart()

        game.update(dt)
        game.draw(screen)
        pygame.display.flip()

    pygame.quit()

if __name__ == '__main__':
    main()