import pygame
import random
import math
import matplotlib.pyplot as plt

# Initializez jocul
pygame.init()

# Constante ecran
WIDTH, HEIGHT = 1200, 800 
FPS = 60

# Culori
BACKGROUND_COLOR = (20, 20, 30)             # Albastru inchis petru fundal
PREY_COLOR = (0, 200, 255)                  # Cyan pentru prada
PREDATOR_COLOR = (255, 60, 60)              # Rosu pentru pradator
FOOD_COLOR = (50, 255, 50)                  # Verde pentru hrana
PREDATOR_BOOST_COLOR = (255, 255, 0)        # Galben pentru boost-ul pradatorului
PLAYER_BOOST_EFFECT_COLOR = (255, 200, 0)   # Galben-portocaliu pentru efectul de boost al jucatorului
OBSTACLE_COLOR = (80, 80, 100)              # Gri-albastrui pentru obstacole
TEXT_COLOR = (220, 220, 220)                # Gri deschis pentru text
DEBUG_COLOR = (50, 50, 50)                  # Gri inchis pentru debug
GRID_COLOR = (50, 50, 70)                   # Gri-albastrui pentru grila

# Constante de Viteza si Praguri
PREY_BASE_SPEED = 2.2                       # Viteza de baza a pradei
PREDATOR_ROAM_SPEED = 3.0                   # Viteza de patrulare a pradatorului
PREDATOR_CHASE_SPEED = 5.0                  # Viteza de urmarire a pradatorului
HUNGER_THRESHOLD = 50.0                     # Pragul de foame pentru prada
REPRO_THRESHOLD = 75.0                      # Pragul de reproducere pentru prada

# Constante Player Predator
PREDATOR_BOOST_SPEED_MULTIPLIER = 1.6       # Multiplicator de viteza in timpul boost-ului
PREDATOR_BOOST_DURATION = 150               # Durata boost-ului in frame-uri
BOOST_ENERGY_VALUE = 50                     # Valoarea de energie oferita de boost
PLAYER_PREDATOR_BASE_SPEED = PREDATOR_CHASE_SPEED * 1.2 
SCORE_PER_PREY = 1                          # Puncte primite la consumarea unei prăzi

# Populatii initiale
INIT_PREY = 30
INIT_PRED = 4                   
INIT_FOOD = 40                  
INIT_OBSTACLES = 4              
INIT_BOOST_ENERGY = 15          

# Constante Boid/Flocking
SEPARATION_RADIUS = 30                      # Raza pentru separare         
COHESION_RADIUS = 80                        # Raza pentru coeziune
ALIGNMENT_RADIUS = 80                       # Raza pentru aliniere

# Setari ecran si fonturi
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Ecosistem Pradatori-Prada: Simulare facuta de Artur")
clock = pygame.time.Clock()
FONT = pygame.font.SysFont("Consolas", 14, bold=True)
TITLE_FONT = pygame.font.SysFont("Arial", 18, bold=True)
SCORE_FONT = pygame.font.SysFont("Arial", 28, bold=True) 
PAUSE_FONT = pygame.font.SysFont("Arial", 40, bold=True)

# Clasa pentru gestionarea istoricului si generarea graficelor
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
# Clasa pentru Hrana
class Food:
    def __init__(self):
        self.position = pygame.math.Vector2(random.uniform(20, WIDTH-20), random.uniform(20, HEIGHT-20))
        self.energy_value = 35
    def draw(self): pygame.draw.circle(screen, FOOD_COLOR, (int(self.position.x), int(self.position.y)), 3)
# Clasa pentru Boost de Energie
class BoostEnergy:
    def __init__(self):
        self.position = pygame.math.Vector2(random.uniform(30, WIDTH-30), random.uniform(30, HEIGHT-30))
        self.energy_value = BOOST_ENERGY_VALUE 
        self.radius = 6
    def draw(self): pygame.draw.circle(screen, PREDATOR_BOOST_COLOR, (int(self.position.x), int(self.position.y)), self.radius)
#Clasa de baza pentru agenti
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
        self.is_player = False

    # miscare si evitare de obstacole/margini ecran
    def update_physics(self, obstacles):
        self.energy -= self.metabolism
        if self.state == "reproducere": return

        avoid = pygame.math.Vector2(0,0)
        for obs in obstacles:
            dist = self.position.distance_to(obs.position)
            if dist < (obs.radius + self.avoid_radius):
                diff = (self.position - obs.position)
                if diff.length() > 0 and dist > 0: 
                    avoid += diff.normalize() / (dist * 0.02)
        if avoid.length() > 0: 
            self.velocity += avoid * 0.5 

        if self.velocity.length() > 0: 
            self.velocity = self.velocity.normalize()
            
        self.position += self.velocity * self.current_speed

        margin = 50
        if self.position.x < margin: self.velocity.x += 0.1
        if self.position.x > WIDTH - margin: self.velocity.x -= 0.1
        if self.position.y < margin: self.velocity.y += 0.1
        if self.position.y > HEIGHT - margin: self.velocity.y -= 0.1
        
        self.position.x = max(0, min(self.position.x, WIDTH))
        self.position.y = max(0, min(self.position.y, HEIGHT))

        self.trail.append(self.position.copy())
        if len(self.trail) > 7: self.trail.pop(0)

    # mecanism pentru reproducere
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

# Clasa pentru Prada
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

        nearest_pred = self._find_nearest(preds, self.vision_radius)
        if nearest_pred:
            self.state = "fuga"
            self.current_speed = PREY_BASE_SPEED * 1.8
            
            diff = self.position - nearest_pred.position
            if diff.length() > 0:
                self.velocity += diff.normalize() * 0.5
            
            if flocking_on: self.apply_flocking(preys, sep_only=True)
        else:
            if flocking_on:
                neighbors = self.apply_flocking(preys)
                if neighbors > 0: self.current_speed += min(neighbors * 0.05, 1.0)
            
            if self.energy < HUNGER_THRESHOLD:
                self.state = "foame"
                food = self._find_nearest(foods, 200)
                if food: 
                    diff = food.position - self.position
                    if diff.length() > 0:
                        dir_to_food = diff.normalize()
                        self.velocity += dir_to_food * 0.3
            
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
                    if diff.length() > 0: sep += diff.normalize() / d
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
#Clasa pentru Pradator
class Predator(Agent):
    """Class representing a predator agent controlled by AI."""
    def __init__(self):
        super().__init__(color=PREDATOR_COLOR)
        self.metabolism = 0.15 
        self.energy = 70
        self.vision_radius = 350
        self.boost_timer = 0
        self.is_boosted = False

    def update(self, context):
        prey_list, pred_list, obstacles = context
        
        # Gestionarea Boost-ului
        if self.boost_timer > 0:
            self.boost_timer -= 1
            self.is_boosted = True
            self.color = (255, 150, 0) 
        else:
            self.is_boosted = False
            self.color = self.original_color 
            
        self.update_physics(obstacles)
        if self.energy <= 0: return None, False
        child = self.handle_reproduction(pred_list)
        if self.state == "reproducere": return child, True

        nearest_prey = self._find_nearest_prey(prey_list)

        # Calculul vitezei cu Boost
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

#Clasa pentru Pradator controlat de jucator
class PlayerPredator(Predator):
    """Pradator special, controlat de jucator (Player Predator)"""
    def __init__(self):
        super().__init__()
        self.color = (255, 150, 255)        # Culore magenta distinctiva
        self.original_color = self.color
        self.metabolism = 0.12        
        self.max_energy = 1500.0            # Il fac NEMURITOR   
        self.energy = 1500.0
        self.size = 8                       # Marime crescuta
        self.current_speed = PLAYER_PREDATOR_BASE_SPEED 
        self.is_player = True
        self.effect_radius = 80       # Raza efectului vizual

    def spawn(self):
        # NU poate face bebe
        return None

    def handle_reproduction(self, partners):
        # Nu poate face bebe
        return None

    def update(self, context):
        base_speed = PLAYER_PREDATOR_BASE_SPEED
        
        # Gestionarea Boost-ului
        if self.boost_timer > 0:
            self.boost_timer -= 1
            self.is_boosted = True
            self.current_speed = base_speed * PREDATOR_BOOST_SPEED_MULTIPLIER
        else:
            self.is_boosted = False
            self.current_speed = base_speed
            
        # Folosim doar obstacolele din context (index 2)
        self.update_physics(context[2]) 
        if self.energy <= 0: return None, False
        
        return None, True

    def draw(self, debug):
        if debug: self.draw_debug()
        
        # Efectul special (Cerc semi-transparent, Magenta) - Activ mereu
        surface = pygame.Surface((self.effect_radius*2, self.effect_radius*2), pygame.SRCALPHA)
        pygame.draw.circle(surface, (255, 150, 255, 30), (self.effect_radius, self.effect_radius), self.effect_radius)
        screen.blit(surface, (int(self.position.x - self.effect_radius), int(self.position.y - self.effect_radius)))
        
        # Efect vizual Boost (Cerc Galben-Portocaliu pulsatoriu)
        if self.is_boosted:
            boost_radius = int(self.size * 2 + (self.boost_timer % 10)) 
            pygame.draw.circle(screen, PLAYER_BOOST_EFFECT_COLOR, (int(self.position.x), int(self.position.y)), boost_radius, 2)
        
        if len(self.trail) > 1: pygame.draw.lines(screen, self.color, False, [(int(p.x), int(p.y)) for p in self.trail], 2)
        
        # Desenarea triunghiului cu marimea crescuta
        angle = self.velocity.angle_to(pygame.math.Vector2(1, 0))
        pts = [pygame.math.Vector2(self.size * 2, 0), pygame.math.Vector2(-self.size, -self.size), pygame.math.Vector2(-self.size, self.size)]
        rot_pts = [self.position + p.rotate(-angle) for p in pts]
        pygame.draw.polygon(screen, self.color, rot_pts)


# Simularea
class Simulation:
    def __init__(self):
        # Populatii
        self.prey = [Prey() for _ in range(INIT_PREY)]
        self.preds = [Predator() for _ in range(INIT_PRED - 1)] 
        self.food = [Food() for _ in range(INIT_FOOD)]
        self.boost_energy = [BoostEnergy() for _ in range(INIT_BOOST_ENERGY)] 
        self.obstacles = [Obstacle() for _ in range(INIT_OBSTACLES)]
        self.history = HistoryManager()
        self.running = True
        
        # Player Setup
        self.player_predator = PlayerPredator()
        self.preds.append(self.player_predator)
        self.key_input = pygame.math.Vector2(0, 0)
        
        # Scor Jucator
        self.player_score = 0
        
        # Configurari Simulare
        self.flocking_enabled = True
        self.food_rate = 15
        self.debug_mode = False
        self.paused = False        
        self.draw_grid = False     

    def run(self):
        while self.running:
            clock.tick(FPS)
            self.handle_input()
            
            if not self.paused:
                self.manage_env()
                self.update_agents()
                self.check_collisions()
                
            self.render()
        pygame.quit()
        self.history.show_final_plots()

    def handle_input(self):
        current_input = pygame.math.Vector2(self.key_input)
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.running = False
            elif event.type == pygame.KEYDOWN:
                # Controlul miscarii Player-ului (Sageti)
                if event.key == pygame.K_UP: current_input.y = -1
                elif event.key == pygame.K_DOWN: current_input.y = 1
                elif event.key == pygame.K_LEFT: current_input.x = -1
                elif event.key == pygame.K_RIGHT: current_input.x = 1
                
                # Controalele generale
                elif event.key == pygame.K_SPACE: self.paused = not self.paused
                elif event.key == pygame.K_g: self.draw_grid = not self.draw_grid
                elif event.key == pygame.K_p: self.prey.append(Prey())
                elif event.key == pygame.K_o: self.preds.append(Predator())
                elif event.key == pygame.K_b: self.obstacles.append(Obstacle())
                elif event.key == pygame.K_LEFTBRACKET: self.food_rate = max(0, self.food_rate - 1)
                elif event.key == pygame.K_RIGHTBRACKET: self.food_rate += 1
                elif event.key == pygame.K_t: self.flocking_enabled = not self.flocking_enabled
                elif event.key == pygame.K_h: self.debug_mode = not self.debug_mode
            
            # Eliberarea tastelor
            elif event.type == pygame.KEYUP:
                if event.key == pygame.K_UP and current_input.y < 0: current_input.y = 0
                elif event.key == pygame.K_DOWN and current_input.y > 0: current_input.y = 0
                elif event.key == pygame.K_LEFT and current_input.x < 0: current_input.x = 0
                elif event.key == pygame.K_RIGHT and current_input.x > 0: current_input.x = 0

        self.key_input = current_input
        
        # Actualizarea directiei Player-ului
        if self.player_predator:
            if self.key_input.length() > 0:
                self.player_predator.velocity = self.key_input.normalize()

    # Gestionarea mediului (aparitia hranei si boost-urilor)
    def manage_env(self):
        if len(self.food) < 60 and random.randint(0, 100) < self.food_rate:
            self.food.append(Food())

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

        # Update Preds (inclusiv PlayerPredator)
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
                    self.prey.remove(p)
                    pred.energy = min(pred.energy + 70, pred.max_energy)
                    
                    # Acumulare scor dacă pradatorul este cel controlat de jucator
                    if pred.is_player:
                        self.player_score += SCORE_PER_PREY 
                        
                    break
        
        # Eating Boost Energy (Predator)
        for pred in self.preds:
            if pred.state == "reproducere": continue
            for b in self.boost_energy[:]:
                if pred.position.distance_to(b.position) < b.radius + 5:
                    self.boost_energy.remove(b)
                    pred.activate_boost()
                    break
    
    def render(self):
        screen.fill(BACKGROUND_COLOR)
        
        if self.draw_grid: self._draw_grid()
            
        for o in self.obstacles: o.draw()
        for f in self.food: f.draw()
        for b in self.boost_energy: b.draw() 
        
        for p in self.prey: p.draw(self.debug_mode)
        for p in self.preds: p.draw(self.debug_mode) 
        
        self.draw_ui()
        
        if self.paused: self._draw_pause_overlay()
            
        pygame.display.flip()

    def _draw_grid(self, step=50):
        for x in range(0, WIDTH, step):
            pygame.draw.line(screen, GRID_COLOR, (x, 0), (x, HEIGHT), 1)
        for y in range(0, HEIGHT, step):
            pygame.draw.line(screen, GRID_COLOR, (0, y), (WIDTH, y), 1)

    def _draw_pause_overlay(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 150))
        screen.blit(overlay, (0, 0))
        
        text = PAUSE_FONT.render("SIMULARE PUSA PE PAUZA", True, (255, 255, 255))
        hint = FONT.render("[SPATIU] pentru a continua", True, (220, 220, 220))
        
        text_rect = text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
        hint_rect = hint.get_rect(center=(WIDTH // 2, HEIGHT // 2 + 50))
        
        screen.blit(text, text_rect)
        screen.blit(hint, hint_rect)

    def draw_ui(self):
        # Panoul de control din stanga
        s = pygame.Surface((240, 220)) 
        s.set_alpha(140); s.fill((0,0,0))
        screen.blit(s, (10,10))
        
        screen.blit(TITLE_FONT.render("CONTROLS & STATS", True, (255,255,255)), (20, 15))
        
        y = 40
        screen.blit(FONT.render(f"Prada: {len(self.prey)}", True, PREY_COLOR), (20, y)); y+=15
        screen.blit(FONT.render(f"Pradator AI: {len(self.preds) - 1}", True, PREDATOR_COLOR), (20, y)); y+=15
        screen.blit(FONT.render(f"Pradator ARTUR: {int(self.player_predator.energy)}", True, self.player_predator.color), (20, y)); y+=20
        
        flock_status = "ON" if self.flocking_enabled else "OFF"
        screen.blit(FONT.render(f"[T] Flocking: {flock_status}", True, TEXT_COLOR), (20, y)); y+=15
        
        screen.blit(FONT.render(f"[[/]] Food Rate: {self.food_rate}%", True, FOOD_COLOR), (20, y)); y+=15
        
        debug_status = "ON" if self.debug_mode else "OFF"
        screen.blit(FONT.render(f"[H] Debug View: {debug_status}", True, TEXT_COLOR), (20, y)); y+=15
        
        grid_status = "ON" if self.draw_grid else "OFF"
        screen.blit(FONT.render(f"[G] Grid View: {grid_status}", True, TEXT_COLOR), (20, y)); y+=15
        
        screen.blit(FONT.render(f"Boost Energy: {len(self.boost_energy)}", True, PREDATOR_BOOST_COLOR), (20, y)); y+=20
        
        pause_status = "PAUSED" if self.paused else "RUNNING"
        color = PREDATOR_COLOR if self.paused else FOOD_COLOR
        screen.blit(FONT.render(f"[SPACE] Status: {pause_status}", True, color), (20, y)); y+=15
        
        screen.blit(FONT.render("Sageti: Control Player | P/O/B: Spawn", True, (150,150,150)), (20, y))
        
        # Contorul de scor din dreapta sus
        score_text = SCORE_FONT.render(f"SCORE: {self.player_score}", True, (255, 255, 255))
        score_rect = score_text.get_rect(topright=(WIDTH - 20, 20))
        screen.blit(score_text, score_rect)

if __name__ == "__main__":
    sim = Simulation()
    sim.run()