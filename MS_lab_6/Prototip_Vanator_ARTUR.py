import pygame
import random
import math
import matplotlib.pyplot as plt

# Initializez jocul
pygame.init()

# Constante dimenisune ecran
WIDTH, HEIGHT = 1200, 800 

# Culori
BACKGROUND_COLOR = (20, 20, 30) # Dark Blue -> pentru fundal
PREY_COLOR = (0, 200, 255)      # Cyan -> pentru prada
PREDATOR_COLOR = (255, 60, 60)  # Red -> pentru pradatori
FOOD_COLOR = (50, 255, 50)      # Green -> pentru hrana
PREDATOR_BOOST_COLOR = (255, 255, 0) # Galben -> NOU: pentru Boost Energy
OBSTACLE_COLOR = (80, 80, 100)  # Grey -> pentru obstacole
TEXT_COLOR = (220, 220, 220)    # Light Grey -> pentru text
DEBUG_COLOR = (50, 50, 50)      # Dark Grey -> pentru debug
GRID_COLOR = (50, 50, 70)       # Culoare pentru grila

# Constante simulare
FPS = 60                        # Cat de fluida sa fie simularea
PREY_BASE_SPEED = 2.2           # Viteza de baza a pradei
PREDATOR_ROAM_SPEED = 3.0       # Viteza de patrulare a pradaorilor
PREDATOR_CHASE_SPEED = 5.0      # Viteza de urmarire a pradaorilor
HUNGER_THRESHOLD = 50.0         # Pragul de foame pentru pradatori
REPRO_THRESHOLD = 75.0          # Pragul de reproducere pentru ambele specii

# NOU: Constante pentru Boost-ul Prădătorilor
PREDATOR_BOOST_SPEED_MULTIPLIER = 1.6 # Prădătorii devin de 1.6 ori mai rapizi
PREDATOR_BOOST_DURATION = 150         # Durata boost-ului (în frame-uri)
BOOST_ENERGY_VALUE = 50               # Energia oferita de Boost Energy

# Populatii initiale
INIT_PREY = 30                  
INIT_PRED = 4                   
INIT_FOOD = 40                  
INIT_OBSTACLES = 4              
INIT_BOOST_ENERGY = 15          # NOU: Numar initial de Boost Energy

# Constante Boid/Flocking
SEPARATION_RADIUS = 30         
COHESION_RADIUS = 80
ALIGNMENT_RADIUS = 80

# Setari ecran
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Ecosistem Pradatori-Prada: Simulare facuta de Artur")
clock = pygame.time.Clock()
FONT = pygame.font.SysFont("Consolas", 14, bold=True)
TITLE_FONT = pygame.font.SysFont("Arial", 18, bold=True)
PAUSE_FONT = pygame.font.SysFont("Arial", 40, bold=True) # Font pentru mesajul de pauză

# Clasa pentru a tine istoric si a afisa graficele la final
class HistoryManager:
    def __init__(self):
        self.time_steps = []
        self.prey_pop = []
        self.pred_pop = []
        self.frame_count = 0

    def log(self, prey_count, pred_count):
        if self.frame_count % 10 == 0:
            self.time_steps.append(self.frame_count)
            self.prey_pop.append(prey_count)
            self.pred_pop.append(pred_count)
        self.frame_count += 1

    def show_final_plots(self):
        if not self.time_steps: return
        print("Generating Report...")
        try:
            plt.figure(figsize=(10, 6))
            plt.plot(self.time_steps, self.prey_pop, label='Prey', color='cyan', alpha=0.8)
            plt.plot(self.time_steps, self.pred_pop, label='Predators', color='red', alpha=0.8)
            plt.title('Ecosystem Stability Analysis')
            plt.xlabel('Time (Frames)')
            plt.ylabel('Population')
            plt.legend()
            plt.grid(True, alpha=0.3)
            plt.show()
        except:
            pass

# Clasa pentru Obstacole
class Obstacle:
    def __init__(self):
        self.position = pygame.math.Vector2(random.uniform(50, WIDTH-50), random.uniform(50, HEIGHT-50))
        self.radius = random.randint(30, 70)
    def draw(self): pygame.draw.circle(screen, OBSTACLE_COLOR, (int(self.position.x), int(self.position.y)), self.radius)

# Clasa pentru papa (Prey Food)
class Food:
    def __init__(self):
        self.position = pygame.math.Vector2(random.uniform(20, WIDTH-20), random.uniform(20, HEIGHT-20))
        self.energy_value = 35
    def draw(self): pygame.draw.circle(screen, FOOD_COLOR, (int(self.position.x), int(self.position.y)), 3)

# NOU: Clasa pentru Boost Energy (Predator Food/Boost)
class BoostEnergy:
    def __init__(self):
        self.position = pygame.math.Vector2(random.uniform(30, WIDTH-30), random.uniform(30, HEIGHT-30))
        self.energy_value = BOOST_ENERGY_VALUE 
        self.radius = 6  # Mai mare decât hrana (3)
    def draw(self): pygame.draw.circle(screen, PREDATOR_BOOST_COLOR, (int(self.position.x), int(self.position.y)), self.radius)

# Clasa Agent
class Agent:
    """Base class for all agents in the simulation."""
    def __init__(self, position=None, color=PREY_COLOR):
        self.position = position or pygame.math.Vector2(random.uniform(0, WIDTH), random.uniform(0, HEIGHT))
        self.velocity = pygame.math.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)).normalize()
        self.color = color
        self.original_color = color
        self.trail = []
        
        self.energy = 80.0
        self.max_energy = 100.0
        self.metabolism = 0.05 
        
        self.state = "plimbare"
        self.mate_target = None
        self.mating_timer = 0
        self.avoid_radius = 45
        self.current_speed = 0

    def update_physics(self, obstacles):
        self.energy -= self.metabolism
        if self.state == "reproducere": return

        # Ocolire bolovani
        avoid = pygame.math.Vector2(0,0)
        for obs in obstacles:
            dist = self.position.distance_to(obs.position)
            if dist < (obs.radius + self.avoid_radius):
                diff = (self.position - obs.position)
                if diff.length() > 0 and dist > 0: 
                    avoid += diff.normalize() / (dist * 0.02)
        if avoid.length() > 0: 
            self.velocity += avoid * 0.5 

        if self.velocity.length() > 0: self.velocity = self.velocity.normalize()
        self.position += self.velocity * self.current_speed

        # Schimb directia sa nu dau cu capul in zid
        margin = 50
        if self.position.x < margin: self.velocity.x += 0.1
        if self.position.x > WIDTH - margin: self.velocity.x -= 0.1
        if self.position.y < margin: self.velocity.y += 0.1
        if self.position.y > HEIGHT - margin: self.velocity.y -= 0.1
        
        self.position.x = max(0, min(self.position.x, WIDTH))
        self.position.y = max(0, min(self.position.y, HEIGHT))

        # Efectul de coada
        self.trail.append(self.position.copy())
        if len(self.trail) > 6: self.trail.pop(0)

    def handle_reproduction(self, partners):
        child = None
        if self.state == "reproducere":
            self.mating_timer -= 1
            self.color = (255, 255, 255)
            if self.mate_target not in partners or self.mate_target.energy <= 0: 
                self.reset_state()
            elif self.mating_timer <= 0:
                child = self.spawn()
                self.reset_state()
        return child

    def reset_state(self):
        self.state = "plimbare"; self.energy -= 45; self.color = self.original_color; self.mate_target = None
    
    def spawn(self): return None
    
    def draw_debug(self):
        pygame.draw.circle(screen, DEBUG_COLOR, (int(self.position.x), int(self.position.y)), 100, 1)

# Clasa pentru aia ce is vanati/fugariti
class Prey(Agent):
    """Class representing a prey agent."""
    def __init__(self): 
        super().__init__(color=PREY_COLOR)
        self.metabolism = 0.08
        self.vision_radius = 150

    def spawn(self): 
        if self.mate_target and self.position.x < self.mate_target.position.x: return Prey()
        return None

    def update(self, context):
        preds, preys, foods, obstacles, flocking_on = context
        
        self.update_physics(obstacles)
        if self.energy <= 0: return None, False
        child = self.handle_reproduction(preys)
        if self.state == "reproducere": return child, True

        self.current_speed = PREY_BASE_SPEED

        # 1. FUGA-prioritara absoluta
        nearest_pred = self._find_nearest(preds, self.vision_radius)
        if nearest_pred:
            self.state = "fuga"
            self.current_speed = PREY_BASE_SPEED * 1.8
            
            diff = self.position - nearest_pred.position
            if diff.length() > 0:
                self.velocity += diff.normalize() * 0.5
            
            if flocking_on: self.apply_flocking(preys, sep_only=True)

        # 2. GRUPAREA-daca nu fugi
        else:
            if flocking_on:
                neighbors = self.apply_flocking(preys)
                if neighbors > 0: self.current_speed += min(neighbors * 0.05, 1.0) # Speed boost in grup
            
            # 3. FOAMEA
            if self.energy < HUNGER_THRESHOLD:
                self.state = "foame"
                food = self._find_nearest(foods, 200)
                if food: 
                    diff = food.position - self.position
                    if diff.length() > 0:
                        dir_to_food = diff.normalize()
                        self.velocity += dir_to_food * 0.3
            
            # 4. IMPERECHEREA
            elif self.energy > REPRO_THRESHOLD:
                self.state = "cautare"
                mate = self._find_mate(preys)
                if mate:
                    diff = mate.position - self.position
                    if diff.length() > 0:
                        self.velocity += diff.normalize() * 0.3
                    
                    if self.position.distance_to(mate.position) < 10:
                        self.start_mating(mate)
            else:
                self.state = "plimbare"

        return child, True

    def apply_flocking(self, preys, sep_only=False):
        sep, ali, coh = pygame.math.Vector2(0,0), pygame.math.Vector2(0,0), pygame.math.Vector2(0,0)
        count = 0
        for o in preys:
            if o is self: continue
            d = self.position.distance_to(o.position)
            if d < COHESION_RADIUS:
                count += 1
                if d < SEPARATION_RADIUS and d > 0: 
                    diff = self.position - o.position
                    if diff.length() > 0:
                        sep += diff.normalize() / d
                if not sep_only:
                    ali += o.velocity
                    coh += o.position
        
        if count > 0:
            if not sep_only:
                if ali.length() > 0: ali = (ali/count).normalize()
                
                coh_dir = (coh/count) - self.position
                if coh_dir.length() > 0: coh = coh_dir.normalize()
            
            if sep.length() > 0: sep = sep.normalize()
            self.velocity += (sep*1.5 + ali*0.8 + coh*0.6) * 0.15
        return count

    def _find_nearest(self, lst, r):
        nearby = [e for e in lst if self.position.distance_to(e.position) < r]
        return min(nearby, key=lambda e: self.position.distance_to(e.position)) if nearby else None

    def _find_mate(self, lst):
        nearby = [p for p in lst if p is not self and p.state=="cautare" and self.position.distance_to(p.position) < self.vision_radius]
        return min(nearby, key=lambda p: self.position.distance_to(p.position)) if nearby else None

    def start_mating(self, p):
        self.state="reproducere"; self.mating_timer=40; self.mate_target=p
        p.state="reproducere"; p.mating_timer=40; p.mate_target=self

    def draw(self, debug):
        if debug: self.draw_debug()
        if len(self.trail) > 1: pygame.draw.lines(screen, self.color, False, [(int(p.x), int(p.y)) for p in self.trail], 1)
        width = 0 if self.energy > HUNGER_THRESHOLD else 1
        pygame.draw.circle(screen, self.color, (int(self.position.x), int(self.position.y)), 4, width)

# Clasa pradator
class Predator(Agent):
    """Class representing a predator agent."""
    def __init__(self):
        super().__init__(color=PREDATOR_COLOR)
        self.metabolism = 0.15 
        self.energy = 70
        self.vision_radius = 350
        # NOU: Stare pentru Boost de Viteză
        self.boost_timer = 0
        self.is_boosted = False

    def spawn(self): 
        if self.mate_target and self.position.x < self.mate_target.position.x: return Predator()
        return None

    def update(self, context):
        prey_list, pred_list, obstacles = context
        
        # NOU: Gestionarea Boost-ului
        if self.boost_timer > 0:
            self.boost_timer -= 1
            self.is_boosted = True
            # Schimbă culoarea pentru feedback
            self.color = (255, 150, 0) 
        else:
            self.is_boosted = False
            self.color = self.original_color # Revine la roșu
        
        self.update_physics(obstacles)
        if self.energy <= 0: return None, False
        child = self.handle_reproduction(pred_list)
        if self.state == "reproducere": return child, True

        nearest_prey = self._find_nearest_prey(prey_list)

        # NOU: Calculul vitezei cu Boost
        current_base_speed = PREDATOR_CHASE_SPEED if nearest_prey else PREDATOR_ROAM_SPEED
        self.current_speed = current_base_speed * PREDATOR_BOOST_SPEED_MULTIPLIER if self.is_boosted else current_base_speed

        if self.energy < 90 and nearest_prey:
            self.state = "alearga"
            diff = nearest_prey.position - self.position
            if diff.length() > 0:
                self.velocity += diff.normalize() * 0.25
        elif self.energy > 60:
             self.state = "cautare"
        else:
            self.state = "plimbare"

        return child, True

    def _find_nearest_prey(self, lst):
        if not lst: return None
        nearby = [p for p in lst if self.position.distance_to(p.position) < 200]
        return min(nearby, key=lambda p: self.position.distance_to(p.position)) if nearby else None
    
    # NOU: Metodă pentru activarea boost-ului la consumarea resursei
    def activate_boost(self):
        self.boost_timer = PREDATOR_BOOST_DURATION
        self.energy = min(self.energy + BOOST_ENERGY_VALUE, self.max_energy)

    def draw(self, debug):
        if debug: self.draw_debug()
        if len(self.trail) > 1: pygame.draw.lines(screen, self.color, False, [(int(p.x), int(p.y)) for p in self.trail], 1)
        angle = self.velocity.angle_to(pygame.math.Vector2(1, 0))
        pts = [pygame.math.Vector2(14, 0), pygame.math.Vector2(-7, -7), pygame.math.Vector2(-7, 7)]
        rot_pts = [self.position + p.rotate(-angle) for p in pts]
        pygame.draw.polygon(screen, self.color, rot_pts)

# SIMULAREA PROPIU-ZISA
class Simulation:
    def __init__(self):
        self.prey = [Prey() for _ in range(INIT_PREY)]
        self.preds = [Predator() for _ in range(INIT_PRED)]
        self.food = [Food() for _ in range(INIT_FOOD)]
        # NOU: Lista pentru Boost Energy
        self.boost_energy = [BoostEnergy() for _ in range(INIT_BOOST_ENERGY)] 
        self.obstacles = [Obstacle() for _ in range(INIT_OBSTACLES)]
        self.history = HistoryManager()
        self.running = True
        
        # Initial Control States
        self.flocking_enabled = True
        self.food_rate = 5
        self.debug_mode = False
        
        # NOU: Stări pentru Pauză și Grilă
        self.paused = False        
        self.draw_grid = False     

    # Rulează simularea
    def run(self):
        while self.running:
            clock.tick(FPS)
            self.handle_input()
            
            # Rulează logica doar dacă nu este în pauză
            if not self.paused:
                self.manage_env()
                self.update_agents()
                self.check_collisions()
                
            self.render()
        pygame.quit()
        self.history.show_final_plots()

    # Gestionează input-ul de la utilizator
    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.running = False
            elif event.type == pygame.KEYDOWN:
                # NOU: Buton de PAUZA (Spacebar)
                if event.key == pygame.K_SPACE:
                    self.paused = not self.paused
                
                # NOU: Buton pentru GRILA (G)
                elif event.key == pygame.K_g:
                    self.draw_grid = not self.draw_grid
                
                # Manual Spawning
                elif event.key == pygame.K_p: self.prey.append(Prey())
                elif event.key == pygame.K_o: self.preds.append(Predator())
                elif event.key == pygame.K_b: self.obstacles.append(Obstacle())
                
                # CONTROL 1: Food Rate
                elif event.key == pygame.K_LEFTBRACKET: self.food_rate = max(0, self.food_rate - 1)
                elif event.key == pygame.K_RIGHTBRACKET: self.food_rate += 1
                
                # CONTROL 2: Flocking Toggle
                elif event.key == pygame.K_t: self.flocking_enabled = not self.flocking_enabled
                
                # CONTROL 3: Debug Toggle
                elif event.key == pygame.K_h: self.debug_mode = not self.debug_mode

    def manage_env(self):
        # Food Spawning
        if len(self.food) < 60 and random.randint(0, 100) < self.food_rate:
            self.food.append(Food())

        # NOU: Boost Energy Spawning (rată mai mică)
        if len(self.boost_energy) < 20 and random.randint(0, 100) < 3: 
            self.boost_energy.append(BoostEnergy())

    def update_agents(self):
        # Update Prey
        next_prey, babies = [], []
        for p in self.prey:
            context = (self.preds, self.prey, self.food, self.obstacles, self.flocking_enabled)
            child, alive = p.update(context)
            if alive: next_prey.append(p)
            if child: babies.append(child)
        self.prey = next_prey + babies

        # Update Preds
        next_pred, p_babies = [], []
        for p in self.preds:
            context = (self.prey, self.preds, self.obstacles)
            child, alive = p.update(context)
            if alive: next_pred.append(p)
            if child: p_babies.append(child)
        self.preds = next_pred + p_babies

        self.history.log(len(self.prey), len(self.preds))

    def check_collisions(self):
        # Eating Food (Prey)
        for p in self.prey:
            if p.state == "reproducere": continue
            for f in self.food[:]:
                if p.position.distance_to(f.position) < 8:
                    self.food.remove(f); p.energy = min(p.energy + f.energy_value, p.max_energy); break
        
        # Eating Prey (Predator)
        for pred in self.preds:
            if pred.state == "reproducere": continue
            for p in self.prey[:]:
                if pred.position.distance_to(p.position) < 12:
                    self.prey.remove(p); pred.energy = min(pred.energy + 70, pred.max_energy); break
        
        # NOU: Eating Boost Energy (Predator)
        for pred in self.preds:
            if pred.state == "reproducere": continue
            for b in self.boost_energy[:]:
                if pred.position.distance_to(b.position) < b.radius + 5:
                    self.boost_energy.remove(b)
                    pred.activate_boost() # Activează boost-ul de viteză și energie
                    break

    def render(self):
        screen.fill(BACKGROUND_COLOR)
        
        # NOU: Desenează grila
        if self.draw_grid:
            self._draw_grid()
            
        for o in self.obstacles: o.draw()
        for f in self.food: f.draw()
        
        # NOU: Desenarea Boost Energy
        for b in self.boost_energy: b.draw() 
        
        for p in self.prey: p.draw(self.debug_mode)
        for p in self.preds: p.draw(self.debug_mode)
        
        self.draw_ui()
        
        # NOU: Desenează overlay-ul de pauză
        if self.paused:
            self._draw_pause_overlay()
            
        pygame.display.flip()

    # NOU: Metoda pentru a desena grila
    def _draw_grid(self, step=50):
        # Linii verticale
        for x in range(0, WIDTH, step):
            pygame.draw.line(screen, GRID_COLOR, (x, 0), (x, HEIGHT), 1)
        # Linii orizontale
        for y in range(0, HEIGHT, step):
            pygame.draw.line(screen, GRID_COLOR, (0, y), (WIDTH, y), 1)

    # NOU: Metoda pentru a desena ecranul de pauză
    def _draw_pause_overlay(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150)) # Negru semi-transparent
        screen.blit(overlay, (0, 0))
        
        text = PAUSE_FONT.render("SIMULARE PUSĂ PE PAUZĂ", True, (255, 255, 255))
        hint = FONT.render("[SPAȚIU] pentru a continua", True, (220, 220, 220))
        
        text_rect = text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
        hint_rect = hint.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 50))
        
        screen.blit(text, text_rect)
        screen.blit(hint, hint_rect)

    def draw_ui(self):
        # Control Panel
        s = pygame.Surface((240, 205)) # Panou mărit
        s.set_alpha(140); s.fill((0,0,0))
        screen.blit(s, (10,10))
        
        # Header
        screen.blit(TITLE_FONT.render("CONTROLS & STATS", True, (255,255,255)), (20, 15))
        
        # Stats
        y = 40
        screen.blit(FONT.render(f"Prey: {len(self.prey)}", True, PREY_COLOR), (20, y)); y+=15
        screen.blit(FONT.render(f"Preds: {len(self.preds)}", True, PREDATOR_COLOR), (20, y)); y+=20
        
        # Controls Status
        flock_status = "ON" if self.flocking_enabled else "OFF"
        screen.blit(FONT.render(f"[T] Flocking: {flock_status}", True, TEXT_COLOR), (20, y)); y+=15
        
        screen.blit(FONT.render(f"[[/]] Food Rate: {self.food_rate}%", True, FOOD_COLOR), (20, y)); y+=15
        
        debug_status = "ON" if self.debug_mode else "OFF"
        screen.blit(FONT.render(f"[H] Debug View: {debug_status}", True, TEXT_COLOR), (20, y)); y+=15
        
        # Status Grila
        grid_status = "ON" if self.draw_grid else "OFF"
        screen.blit(FONT.render(f"[G] Grid View: {grid_status}", True, TEXT_COLOR), (20, y)); y+=15
        
        # NOU: Status Boost Energy
        screen.blit(FONT.render(f"Boost Energy: {len(self.boost_energy)}", True, PREDATOR_BOOST_COLOR), (20, y)); y+=20
        
        # Status Pauză
        pause_status = "PAUSED" if self.paused else "RUNNING"
        color = PREDATOR_COLOR if self.paused else FOOD_COLOR
        screen.blit(FONT.render(f"[SPACE] Status: {pause_status}", True, color), (20, y)); y+=15
        
        screen.blit(FONT.render("P/O: Add Agents | B: Obstacle", True, (150,150,150)), (20, y))

if __name__ == "__main__":
    sim = Simulation()
    sim.run()