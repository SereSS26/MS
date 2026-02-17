import pygame
import random
import math
import matplotlib.pyplot as plt

# ====================================================================
# 🎨 CONSTANTE DE SIMULARE ȘI GRAFICĂ
# ====================================================================

# Initializez jocul
pygame.init()

# Constante dimenisune ecran
WIDTH, HEIGHT = 1200, 800 

# Culori
BACKGROUND_COLOR = (20, 20, 30) 
PREY_COLOR = (0, 200, 255)      
PREDATOR_COLOR = (255, 60, 60)  
PLAYER_PREDATOR_COLOR = (255, 80, 0) 
SPEED_BOOST_COLOR = (255, 255, 0) 
FOOD_COLOR = (50, 255, 50)      
TRUNK_COLOR = (139, 69, 19)     
OBSTACLE_COLOR = (80, 80, 100)  
TEXT_COLOR = (220, 220, 220)    
DEBUG_COLOR = (50, 50, 50)      
GRID_COLOR = (40, 40, 60)       # NOU: Culoarea grilei (discret)

# Constante simulare
FPS = 60                       
PREY_BASE_SPEED = 2.2          
PREDATOR_ROAM_SPEED = 3.0       
PREDATOR_CHASE_SPEED = 5.0      
HUNGER_THRESHOLD = 50.0        
REPRO_THRESHOLD = 75.0          

# Constante Power-up
BOOST_DURATION = 180            
BOOST_FACTOR = 1.5              
MAX_BOOSTS = 3                  

# NOU: Constanta Grilă
GRID_SPACING = 50               # Distanța dintre liniile de grilă (în pixeli)

# Populatii initiale
INIT_PREY = 30                 
INIT_PRED = 4                   
INIT_FOOD = 40                  
INIT_OBSTACLES = 4              

# Comportamentul de stol (Flocking)
SEPARATION_RADIUS = 30         
COHESION_RADIUS = 80
ALIGNMENT_RADIUS = 80

# Setari ecran
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Ecosistem Pradatori-Prada: Simulare de Artur (Grid)")
clock = pygame.time.Clock()
FONT = pygame.font.SysFont("Consolas", 14, bold=True)
TITLE_FONT = pygame.font.SysFont("Arial", 18, bold=True)


# ====================================================================
# 📊 CLASA HISTORY MANAGER
# ====================================================================

class HistoryManager:
    """Clasa pentru a tine istoric si a afisa graficele la final."""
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
        except Exception as e:
            print(f"Error displaying plot: {e}")


# ====================================================================
# 🌎 CLASELE DE MEDIU (OBSTACLE, FOOD, SPEEDBOOST)
# ====================================================================

class Obstacle:
    """Clasa pentru Obstacole."""
    def __init__(self):
        self.position = pygame.math.Vector2(random.uniform(50, WIDTH-50), random.uniform(50, HEIGHT-50))
        self.radius = random.randint(30, 70)
    def draw(self): pygame.draw.circle(screen, OBSTACLE_COLOR, (int(self.position.x), int(self.position.y)), self.radius)

class Food:
    """Clasa pentru papa (un copac stilizat)."""
    def __init__(self):
        self.position = pygame.math.Vector2(random.uniform(20, WIDTH-20), random.uniform(20, HEIGHT-20))
        self.energy_value = 35
        self.size_scale = random.uniform(0.7, 1.3) 

    def draw(self): 
        base_x, base_y = int(self.position.x), int(self.position.y)
        trunk_height = int(10 * self.size_scale)
        trunk_width = int(3 * self.size_scale)
        branch_length = int(7 * self.size_scale)
        leaf_radius = int(4 * self.size_scale)

        # Trunchiul copacului
        pygame.draw.line(screen, TRUNK_COLOR, (base_x, base_y), (base_x, base_y - trunk_height), trunk_width)

        # Ramuri
        pygame.draw.line(screen, TRUNK_COLOR, (base_x, base_y - trunk_height // 2), 
                         (base_x - branch_length, base_y - trunk_height // 2 - branch_length // 2), trunk_width - 1)
        pygame.draw.line(screen, TRUNK_COLOR, (base_x, base_y - trunk_height // 2), 
                         (base_x + branch_length, base_y - trunk_height // 2 - branch_length // 2), trunk_width - 1)
        pygame.draw.line(screen, TRUNK_COLOR, (base_x, base_y - trunk_height), 
                         (base_x + random.randint(-branch_length//2, branch_length//2), base_y - trunk_height - branch_length), trunk_width - 1)
        
        # Frunziș
        pygame.draw.circle(screen, FOOD_COLOR, (base_x, base_y - trunk_height - leaf_radius), leaf_radius)
        pygame.draw.circle(screen, FOOD_COLOR, (base_x - branch_length + leaf_radius//2, base_y - trunk_height // 2 - branch_length // 2), leaf_radius)
        pygame.draw.circle(screen, FOOD_COLOR, (base_x + branch_length - leaf_radius//2, base_y - trunk_height // 2 - branch_length // 2), leaf_radius)
        for _ in range(3):
            leaf_offset_x = random.randint(-leaf_radius, leaf_radius)
            leaf_offset_y = random.randint(-leaf_radius, leaf_radius)
            pygame.draw.circle(screen, FOOD_COLOR, (base_x + leaf_offset_x, base_y - trunk_height - leaf_radius + leaf_offset_y), leaf_radius - 1)

class SpeedBoost: # Clasa Power-up
    """Oferă prădătorilor un boost temporar de viteză."""
    def __init__(self):
        self.position = pygame.math.Vector2(random.uniform(50, WIDTH-50), random.uniform(50, HEIGHT-50))
        self.radius = 8
        self.boost_value = BOOST_FACTOR
        self.duration = BOOST_DURATION

    def draw(self): 
        # Desenăm un cerc galben (SPEED_BOOST_COLOR)
        pygame.draw.circle(screen, SPEED_BOOST_COLOR, (int(self.position.x), int(self.position.y)), self.radius)
        # Adaugăm un mic detaliu pentru a indica 'viteză' (opțional, ca un fulger mic)
        pygame.draw.line(screen, BACKGROUND_COLOR, (int(self.position.x) - 3, int(self.position.y)), (int(self.position.x) + 3, int(self.position.y)), 2)


# ====================================================================
# 🧬 CLASA DE BAZĂ AGENT 
# ====================================================================

class Agent:
    """Clasa de bază pentru toți agenții din simulare (Pradă și Prădători)."""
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

    def _apply_obstacle_avoidance(self, obstacles):
        """Aplică forța de evitare a obstacolelor."""
        avoid = pygame.math.Vector2(0,0)
        for obs in obstacles:
            dist = self.position.distance_to(obs.position)
            if dist < (obs.radius + self.avoid_radius):
                diff = (self.position - obs.position)
                if diff.length() > 0 and dist > 0: 
                    avoid += diff.normalize() / (dist * 0.02)
        if avoid.length() > 0: 
            self.velocity += avoid * 0.5 

    def update_physics(self, obstacles):
        """Actualizează poziția, viteza și consumul de energie."""
        self.energy -= self.metabolism
        if self.state == "reproducere": return

        self._apply_obstacle_avoidance(obstacles)

        if self.velocity.length() > 0: self.velocity = self.velocity.normalize()
        self.position += self.velocity * self.current_speed

        margin = 50
        if self.position.x < margin: self.velocity.x += 0.1
        if self.position.x > WIDTH - margin: self.velocity.x -= 0.1
        if self.position.y < margin: self.velocity.y += 0.1
        if self.position.y > HEIGHT - margin: self.velocity.y -= 0.1
        
        self.position.x = max(0, min(self.position.x, WIDTH))
        self.position.y = max(0, min(self.position.y, HEIGHT))

        self.trail.append(self.position.copy())
        if len(self.trail) > 6: self.trail.pop(0)

    def handle_reproduction(self, partners):
        """Gestionează ciclul de împerechere."""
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
        """Resetează starea după reproducere sau o întrerupere."""
        self.state = "plimbare"
        self.energy -= 45
        self.color = self.original_color
        self.mate_target = None
    
    def spawn(self): return None 
    
    def start_mating(self, p):
        """Inițiază procesul de împerechere (Metodă comună)."""
        self.state="reproducere"; self.mating_timer=40; self.mate_target=p
        p.state="reproducere"; p.mating_timer=40; p.mate_target=self

    def draw_debug(self):
        """Afișează raza de viziune (debug)."""
        pygame.draw.circle(screen, DEBUG_COLOR, (int(self.position.x), int(self.position.y)), 100, 1)

    def _find_nearest(self, lst, r):
        """Găsește cel mai apropiat element din listă în raza r."""
        nearby = [e for e in lst if self.position.distance_to(e.position) < r]
        return min(nearby, key=lambda e: self.position.distance_to(e.position)) if nearby else None


# ====================================================================
# 🐇 CLASA PREY (PRADĂ)
# ====================================================================

class Prey(Agent):
    """Clasa reprezentând un agent pradă."""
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
        """Implementează regulile Boids (Separation, Cohesion, Alignment)."""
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

    def _find_mate(self, lst):
        """Cauta un partener disponibil in zona de vizibilitate."""
        nearby = [p for p in lst if p is not self and p.state=="cautare" and self.position.distance_to(p.position) < self.vision_radius]
        return self._find_nearest(nearby, self.vision_radius)

    def draw(self, debug):
        if debug: self.draw_debug()
        if len(self.trail) > 1: pygame.draw.lines(screen, self.color, False, [(int(p.x), int(p.y)) for p in self.trail], 1)
        width = 0 if self.energy > HUNGER_THRESHOLD else 1 
        pygame.draw.circle(screen, self.color, (int(self.position.x), int(self.position.y)), 4, width)


# ====================================================================
# 🐅 CLASA PREDATOR (PRADATOR) - MODIFICATĂ PENTRU JUCĂTOR ȘI BOOST
# ====================================================================

class Predator(Agent):
    """Clasa reprezentând un agent prădător."""
    def __init__(self):
        super().__init__(color=PREDATOR_COLOR)
        self.metabolism = 0.15 
        self.energy = 70
        self.vision_radius = 350
        self.is_player_controlled = False
        self.manual_velocity = pygame.math.Vector2(0, 0)
        self.original_color = PREDATOR_COLOR
        self.PLAYER_SPEED_BONUS = 2.0
        self.invincibility = False
        self.speed_boost_timer = 0
        self.boost_factor = 1.0 
        self.boost_vision_radius = 300 

    def spawn(self): 
        if self.is_player_controlled:
            return None 
        if self.mate_target and self.position.x < self.mate_target.position.x: return Predator()
        return None
    
    def apply_boost(self, factor, duration):
        """Aplică power-up-ul de viteză."""
        self.speed_boost_timer = duration
        self.boost_factor = factor
        self.metabolism = 0.15 * 1.2 # Cost marginal pentru boost (opțional)

    def update(self, context):
        prey_list, pred_list, obstacles, boosts = context 
        
        # 1. GESTIONARE BOOST
        if self.speed_boost_timer > 0:
            self.speed_boost_timer -= 1
        else:
            self.boost_factor = 1.0
            self.metabolism = 0.15 # Reset metabolism
        
        # Setează viteza de bază și culoarea
        if self.is_player_controlled:
            self.invincibility = True
            self.current_speed_base = (PREDATOR_CHASE_SPEED + self.PLAYER_SPEED_BONUS) * self.boost_factor
            self.color = PLAYER_PREDATOR_COLOR
        else:
            self.invincibility = False
            self.current_speed_base = PREDATOR_CHASE_SPEED * self.boost_factor
            self.color = self.original_color

        self.update_physics(obstacles)
        
        if self.energy <= 0 and not self.invincibility: 
            return None, False
        
        # Logica controlului manual
        if self.is_player_controlled:
            if self.manual_velocity.length() > 0:
                self.velocity = self.manual_velocity.normalize()
                self.current_speed = self.current_speed_base
            else:
                self.current_speed = PREDATOR_ROAM_SPEED * self.boost_factor
            self.state = "manual"
            return None, True 
        
        # --- Logica AI începe aici ---

        # Logica AI: Reproducere
        child = self.handle_reproduction(pred_list)
        if self.state == "reproducere": return child, True

        # Logica AI: Vânătoare/Plimbare
        nearest_prey = self._find_nearest_prey(prey_list)

        if self.energy < 90 and nearest_prey:
            self.state = "alearga"
            self.current_speed = self.current_speed_base
            diff = nearest_prey.position - self.position
            if diff.length() > 0:
                self.velocity += diff.normalize() * 0.25
        elif self.energy > REPRO_THRESHOLD:
             self.state = "cautare"
             self.current_speed = PREDATOR_ROAM_SPEED
             mate = self._find_mate(pred_list) 
             if mate:
                 diff = mate.position - self.position
                 if diff.length() > 0: self.velocity += diff.normalize() * 0.3
                 if self.position.distance_to(mate.position) < 10: 
                     self.start_mating(mate) 
        else:
            self.state = "plimbare"
            self.current_speed = PREDATOR_ROAM_SPEED 

        return child, True

    def _find_nearest_prey(self, lst):
        if not lst: return None
        nearby = [p for p in lst if self.position.distance_to(p.position) < self.vision_radius]
        return min(nearby, key=lambda p: self.position.distance_to(p.position)) if nearby else None

    def _find_mate(self, lst):
        """Cauta partener pentru reproducere (excluzând prădătorul controlat)."""
        nearby = [p for p in lst if p is not self and p.state=="cautare" and self.position.distance_to(p.position) < self.vision_radius and not p.is_player_controlled]
        return self._find_nearest(nearby, self.vision_radius)
        
    def draw(self, debug):
        if debug: self.draw_debug()
        
        # Efectul de foc pentru prădătorul controlat (Desenare)
        if self.is_player_controlled:
            
            fire_colors_and_radii = [
                ((255, 0, 0, 150), 22),  
                ((255, 100, 0, 100), 18), 
                ((255, 200, 0, 80), 14), 
                ((255, 255, 50, 60), 10)  
            ]
            
            for (r, g, b, a), current_max_radius in fire_colors_and_radii:
                s = pygame.Surface((current_max_radius * 2, current_max_radius * 2), pygame.SRCALPHA)
                offset_x = random.randint(-2, 2)
                offset_y = random.randint(-2, 2)
                pygame.draw.circle(s, (r, g, b, a), (s.get_width() // 2 + offset_x, s.get_height() // 2 + offset_y), current_max_radius)
                screen.blit(s, (int(self.position.x - s.get_width() // 2), int(self.position.y - s.get_height() // 2)))

        # Efect vizual pentru boost activ (pulsare galbenă)
        if self.boost_factor > 1.0:
            boost_radius = int(8 + (self.speed_boost_timer % 10) * 0.5)
            pygame.draw.circle(screen, SPEED_BOOST_COLOR, (int(self.position.x), int(self.position.y)), boost_radius, 2)

        if len(self.trail) > 1: pygame.draw.lines(screen, self.color, False, [(int(p.x), int(p.y)) for p in self.trail], 1)
        
        # Desenarea triunghiului (prădătorul)
        angle = self.velocity.angle_to(pygame.math.Vector2(1, 0))
        pts = [pygame.math.Vector2(14, 0), pygame.math.Vector2(-7, -7), pygame.math.Vector2(-7, 7)]
        rot_pts = [self.position + p.rotate(-angle) for p in pts]
        pygame.draw.polygon(screen, self.color, rot_pts)


# ====================================================================
# 🧪 CLASA SIMULATION (LOGICA PRINCIPALĂ)
# ====================================================================

class Simulation:
    """Clasa care gestionează întreaga simulare."""
    def __init__(self):
        self.prey = [Prey() for _ in range(INIT_PREY)]
        self.preds = [Predator() for _ in range(INIT_PRED)]
        self.food = [Food() for _ in range(INIT_FOOD)]
        self.obstacles = [Obstacle() for _ in range(INIT_OBSTACLES)]
        self.boosts = [] 
        self.history = HistoryManager()
        self.running = True
        
        self.flocking_enabled = True
        self.food_rate = 5
        self.debug_mode = False
        self.grid_enabled = False # NOU: Starea inițială a grilei

        # Control jucător
        self.controlled_predator = None
        if self.preds:
            self.preds[0].is_player_controlled = True
            self.controlled_predator = self.preds[0]
            self.controlled_predator.original_color = PLAYER_PREDATOR_COLOR

    def draw_grid(self): # NOU: Metoda de desenare a grilei
        """Desenează linii orizontale și verticale pe tot ecranul."""
        for x in range(0, WIDTH, GRID_SPACING):
            pygame.draw.line(screen, GRID_COLOR, (x, 0), (x, HEIGHT))
        for y in range(0, HEIGHT, GRID_SPACING):
            pygame.draw.line(screen, GRID_COLOR, (0, y), (WIDTH, y))
            
    def run(self):
        while self.running:
            clock.tick(FPS)
            self.handle_input()
            self.manage_env()
            self.update_agents()
            self.check_collisions()
            self.render()
        pygame.quit()
        self.history.show_final_plots()

    def handle_input(self):
        """Gestionează input-ul de la tastatură (inclusiv controlul jucătorului și grila)."""
        
        if self.controlled_predator:
            self.controlled_predator.manual_velocity = pygame.math.Vector2(0, 0)

        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p: self.prey.append(Prey())
                elif event.key == pygame.K_o: self.preds.append(Predator())
                elif event.key == pygame.K_b: self.obstacles.append(Obstacle())
                
                elif event.key == pygame.K_LEFTBRACKET: self.food_rate = max(0, self.food_rate - 1)
                elif event.key == pygame.K_RIGHTBRACKET: self.food_rate += 1
                
                elif event.key == pygame.K_t: self.flocking_enabled = not self.flocking_enabled
                
                elif event.key == pygame.K_h: self.debug_mode = not self.debug_mode

                elif event.key == pygame.K_g: # NOU: Toggle Grilă
                    self.grid_enabled = not self.grid_enabled
        
        keys = pygame.key.get_pressed()
        if self.controlled_predator:
            vx, vy = 0, 0
            
            if keys[pygame.K_w] or keys[pygame.K_UP]: vy -= 1
            if keys[pygame.K_s] or keys[pygame.K_DOWN]: vy += 1
            if keys[pygame.K_a] or keys[pygame.K_LEFT]: vx -= 1
            if keys[pygame.K_d] or keys[pygame.K_RIGHT]: vx += 1
                
            if vx != 0 or vy != 0:
                self.controlled_predator.manual_velocity = pygame.math.Vector2(vx, vy)


    def manage_env(self):
        # Food Spawning
        if len(self.food) < 60 and random.randint(0, 100) < self.food_rate:
            self.food.append(Food())

        # SpeedBoost Spawning (1% șansă pe cadru)
        if len(self.boosts) < MAX_BOOSTS and random.randint(0, 100) < 1:
            self.boosts.append(SpeedBoost())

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
            context = (self.prey, self.preds, self.obstacles, self.boosts) 
            child, alive = p.update(context)
            if alive: next_pred.append(p)
            if child: p_babies.append(child)
        self.preds = next_pred + p_babies

        if self.controlled_predator and self.controlled_predator not in self.preds:
            self.controlled_predator = None

        self.history.log(len(self.prey), len(self.preds))

    def check_collisions(self):
        # Eating Food
        for p in self.prey:
            if p.state == "reproducere": continue
            food_to_remove = []
            for f in self.food:
                if p.position.distance_to(f.position) < 15: 
                    food_to_remove.append(f)
                    p.energy = min(p.energy + f.energy_value, p.max_energy)
                    break 
            for f in food_to_remove:
                self.food.remove(f)

        # Eating Prey
        prey_to_remove = []
        for pred in self.preds:
            if pred.state == "reproducere": continue
            for p in self.prey:
                if pred.position.distance_to(p.position) < 12:
                    prey_to_remove.append(p)
                    pred.energy = min(pred.energy + 70, pred.max_energy)
                    break
        
        for p in prey_to_remove:
            if p in self.prey: self.prey.remove(p)

        # Coliziunea cu SpeedBoost (EXCLUSIVITATE PENTRU JUCĂTOR)
        boosts_to_remove = []
        
        if self.controlled_predator:
            player_pred = self.controlled_predator
            for boost in self.boosts:
                if player_pred.position.distance_to(boost.position) < boost.radius + 5:
                    player_pred.apply_boost(boost.boost_value, boost.duration)
                    boosts_to_remove.append(boost)
                    break 
        
        for boost in boosts_to_remove:
            if boost in self.boosts: self.boosts.remove(boost)


    def render(self):
        screen.fill(BACKGROUND_COLOR)
        
        if self.grid_enabled: # NOU: Desenează grila înainte de obiecte
            self.draw_grid()
            
        for o in self.obstacles: o.draw()
        for f in self.food: f.draw()
        for b in self.boosts: b.draw() 
        for p in self.prey: p.draw(self.debug_mode)
        for p in self.preds: p.draw(self.debug_mode)
        
        self.draw_ui()
        pygame.display.flip()

    def draw_ui(self):
        # Control Panel Background
        s = pygame.Surface((280, 240)) # Mărim panoul
        s.set_alpha(140); s.fill((0,0,0))
        screen.blit(s, (10,10))
        
        # Header
        screen.blit(TITLE_FONT.render("CONTROLS & STATS", True, (255,255,255)), (20, 15))
        
        # Stats
        y = 40
        screen.blit(FONT.render(f"Prey: {len(self.prey)}", True, PREY_COLOR), (20, y)); y+=15
        screen.blit(FONT.render(f"Preds: {len(self.preds)}", True, PREDATOR_COLOR), (20, y)); y+=15
        screen.blit(FONT.render(f"Boosts: {len(self.boosts)}", True, SPEED_BOOST_COLOR), (20, y)); y+=20
        
        # Controls Status
        flock_status = "ON" if self.flocking_enabled else "OFF"
        screen.blit(FONT.render(f"[T] Flocking: {flock_status}", True, TEXT_COLOR), (20, y)); y+=15
        
        screen.blit(FONT.render(f"[[/]] Food Rate: {self.food_rate}%", True, FOOD_COLOR), (20, y)); y+=15
        
        debug_status = "ON" if self.debug_mode else "OFF"
        screen.blit(FONT.render(f"[H] Debug View: {debug_status}", True, TEXT_COLOR), (20, y)); y+=15
        
        grid_status = "ON" if self.grid_enabled else "OFF" # NOU: Status Grilă
        screen.blit(FONT.render(f"[G] Grid: {grid_status}", True, TEXT_COLOR), (20, y)); y+=20
        
        screen.blit(FONT.render("P/O: Add Agents | B: Obstacle", True, (150,150,150)), (20, y)); y+=25

        # Player Control Status
        if self.controlled_predator:
             screen.blit(FONT.render("CONTROL MANUAL: ON", True, PLAYER_PREDATOR_COLOR), (20, y)); y+=15
             if self.controlled_predator.speed_boost_timer > 0:
                 screen.blit(FONT.render(f"BOOST ACTIV: {self.controlled_predator.speed_boost_timer}", True, SPEED_BOOST_COLOR), (20, y)); y+=15
             else:
                 y+=15 # Spațiu
             screen.blit(FONT.render("Taste: WASD / SAGETI", True, PLAYER_PREDATOR_COLOR), (20, y))
        else:
             screen.blit(FONT.render("CONTROL MANUAL: OFF (Agent mort)", True, TEXT_COLOR), (20, y))


if __name__ == "__main__":
    sim = Simulation()
    sim.run()