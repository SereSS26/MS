import pygame
import random
import math
import matplotlib.pyplot as plt

# Initializez Pygame
pygame.init()
WIDTH, HEIGHT = 1000, 700

# Culori
BG_COLOR = (20, 20, 25)                 # Culoarea de fundal
SUSCEPTIBLE_COLOR = (50, 150, 255)      # Culoarea Susceptibililor
INFECTED_COLOR = (255, 50, 50)          # Culoarea Infectatilor
RECOVERED_COLOR = (50, 200, 100)        # Culoarea Vindecatilor
QUARANTINE_COLOR = (255, 255, 0)        # Culoarea Zonei de Carantina
INFECT_SQUARE_COLOR = (139, 69, 19)     # Culoarea Patratului de Infectie
DOCTOR_COLOR = (255, 180, 0)            # Culoarea Doctorului
ENEMY_COLOR = (128, 0, 128)             # Culoarea Inamicului 
TEXT_COLOR = (220, 220, 220)            # Culoarea textului
GUIDE_COLOR = (80, 80, 80)              # Culoarea liniilor de ghidare
OBSTACLE_COLOR = (80, 80, 100)          # Culoarea obstacolelor
PAUSE_OVERLAY_COLOR = (0, 0, 0, 150)    # Culoare semi-transparentă pentru pauza

# Parametri Simulare
POPULATION_SIZE = 150                   # Numarul total de agenti ce participa la simularea COVID19 a lui Artur
INIT_INFECTED = 5                       # Am crescut la 5 pentru a porni infectia
AGENT_RADIUS = 5                        
AGENT_SPEED = 2.0
INIT_OBSTACLES = 2                      # Numarul initial de obstacole

# Pentru Doctor
DOCTOR_RADIUS = 40 
DOCTOR_SPEED = 4.0 

# Pentru Inamic 
ENEMY_RADIUS = 45                       # Raza de actiune a Inamicului (similar cu DOCTOR_RADIUS)
ENEMY_SPEED = 3.5                       # Viteza Inamicului
ENEMY_KILL_CHANCE = 1.0                 # Sansa de a "elimina" doctorul per frame (Ex: 1.0% pe frame)
ENEMY_INFECTION_CHANCE = 5.0            # Sansa de infectare cand Doctorul e eliminat (Ex: 5.0% pe frame)

# Logica Virusului
RECOVERY_TIME = 600            
RECOVERY_CHANCE = 50.0         
VACCINE_EFFICACY = 75.0

# Parametri ZONA DE INFECTIE 
SQUARE_SIZE = 250                       # Dimensiunea laturii 
ZONE_CHANCE = 15.0                      # Rata de infectare în zona pătrată

FPS = 60
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Simulare COVID19  - ARTUR vs DUSMAN")
clock = pygame.time.Clock()
FONT = pygame.font.SysFont("Consolas", 14, bold=True)
TITLE_FONT = pygame.font.SysFont("Arial", 18, bold=True)
PAUSE_FONT = pygame.font.SysFont("Arial", 40, bold=True)

# Stari
STATE_SUSCEPTIBLE = 0                   # Sanatos
STATE_INFECTED = 1                      # Infectat
STATE_RECOVERED = 2                     # Vindecat

# Clasa Obstacol
class Obstacle:
    def __init__(self):
        self.position = pygame.math.Vector2(random.uniform(50, WIDTH-50), random.uniform(50, HEIGHT-50))
        self.radius = random.randint(30, 70)
        self.avoid_radius = self.radius + 10 # Raza de evitare
    def draw(self): 
        pygame.draw.circle(screen, OBSTACLE_COLOR, (int(self.position.x), int(self.position.y)), self.radius)

# Clasa pentru zona de Carantina
class QuarantineZone:
    def __init__(self, size):
        # Centrare in partea dreapta-sus
        x = WIDTH - size - 50
        y = 50
        self.rect = pygame.Rect(x, y, size, size)
        self.active = False # Poate fi activata/dezactivata

    def draw(self):
        if self.active:
            s = pygame.Surface((self.rect.w, self.rect.h), pygame.SRCALPHA)
            s.set_alpha(50)
            s.fill(QUARANTINE_COLOR)
            screen.blit(s, (self.rect.x, self.rect.y))
            pygame.draw.rect(screen, QUARANTINE_COLOR, self.rect, 2)
            screen.blit(FONT.render("CARANTINA [Q]", True, QUARANTINE_COLOR), (self.rect.x + 5, self.rect.y + 5))

    def get_center(self):
        return pygame.math.Vector2(self.rect.centerx, self.rect.centery)

# Clasa pentru zona de infectie cu COVID19
class InfectionSquareZone:
    def __init__(self, size):
        # Centrare în mijlocul ecranului
        x = WIDTH // 2 - size // 2
        y = HEIGHT // 2 - size // 2
        self.rect = pygame.Rect(x, y, size, size)
        self.active = False # Poate fi activata/dezactivata

    def draw(self):
        if self.active:
            s = pygame.Surface((self.rect.w, self.rect.h), pygame.SRCALPHA)
            s.set_alpha(80)
            s.fill(INFECT_SQUARE_COLOR)
            screen.blit(s, (self.rect.x, self.rect.y))
            pygame.draw.rect(screen, INFECT_SQUARE_COLOR, self.rect, 3)
            screen.blit(FONT.render("COVID19-VIRUS PERICULOS [I]", True, INFECT_SQUARE_COLOR), (self.rect.x + 5, self.rect.y + 5))
            
    def check_collision(self, position):
        return self.rect.collidepoint(position.x, position.y)

# Clasa pentru Doctor/Jucator
class Doctor:
    def __init__(self): 
        center_x = WIDTH // 2
        center_y = HEIGHT // 2
        self.position = pygame.math.Vector2(center_x, center_y)
        self.radius = AGENT_RADIUS + 3
        self.healing_radius = DOCTOR_RADIUS
        self.avoid_radius_doctor = 20 # Raza de evitare specifica Doctorului

    def handle_input(self, keys, obstacles): 
        input_vel = pygame.math.Vector2(0, 0)
        if keys[pygame.K_LEFT]: input_vel.x = -1
        if keys[pygame.K_RIGHT]: input_vel.x = 1
        if keys[pygame.K_UP]: input_vel.y = -1
        if keys[pygame.K_DOWN]: input_vel.y = 1
        
        if input_vel.length() > 0:
            input_vel = input_vel.normalize()
        
        target_velocity = input_vel
        
        # Logica de Evitare a Obstacolelor
        avoidance_force = pygame.math.Vector2(0,0)
        for obs in obstacles:
            dist = self.position.distance_to(obs.position)
            if dist < (obs.avoid_radius + self.avoid_radius_doctor):
                diff = (self.position - obs.position)
                if diff.length() > 0 and dist > 0: 
                    # Forta de respingere invers proportionala cu patratul distantei
                    avoidance_force += diff.normalize() * (1.0 / dist**2) * 80 
        
        if avoidance_force.length() > 0: 
            avoidance_force = avoidance_force.normalize()
            target_velocity += avoidance_force * 0.8 # Aplică forta de evitare
        
        final_velocity = target_velocity if target_velocity.length() > 0 else input_vel
        if final_velocity.length() > 0: final_velocity = final_velocity.normalize()

        self.position += final_velocity * DOCTOR_SPEED
        
        # Mentine doctorul in limitele ecranului
        self.position.x = max(self.radius, min(self.position.x, WIDTH - self.radius))
        self.position.y = max(self.radius, min(self.position.y, HEIGHT - self.radius))

    def draw(self):
        s = pygame.Surface((self.healing_radius * 2, self.healing_radius * 2), pygame.SRCALPHA)
        color = DOCTOR_COLOR + (50,)
        pygame.draw.circle(s, color, (self.healing_radius, self.healing_radius), self.healing_radius)
        screen.blit(s, (self.position.x - self.healing_radius, self.position.y - self.healing_radius))
        
        pygame.draw.circle(screen, DOCTOR_COLOR, (int(self.position.x), int(self.position.y)), self.radius)
        pygame.draw.line(screen, (255, 255, 255), (self.position.x - 3, self.position.y), (self.position.x + 3, self.position.y), 1)
        pygame.draw.line(screen, (255, 255, 255), (self.position.x, self.position.y - 3), (self.position.x, self.position.y + 3), 1)

# Clasa pentru Inamicul Doctorului
class EnemyDoctor:
    def __init__(self, target_doctor):
        self.position = pygame.math.Vector2(WIDTH - 50, HEIGHT - 50)  # Porneste din coltul opus
        self.radius = AGENT_RADIUS + 3
        self.hostile_radius = ENEMY_RADIUS
        self.avoid_radius_enemy = 20
        self.target = target_doctor  # Referinta la obiectul Doctor (poate fi None)
        self.velocity = pygame.math.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)).normalize() # Viteză internă pentru mișcare liberă

    def update(self, obstacles):
        # 1. Comportament de Urmarire
        target_velocity = pygame.math.Vector2(0, 0)
        
        if self.target:
            # Urmareste doctorul
            direction = (self.target.position - self.position)
            if direction.length() > 0:
                target_velocity = direction.normalize()
        else:
            # Daca doctorul a fost eliminat, se misca aiurea
            
            # Schimba directia cand atinge marginile ecranului
            if self.position.x <= self.radius: self.velocity.x = abs(self.velocity.x) 
            if self.position.x >= WIDTH - self.radius: self.velocity.x = -abs(self.velocity.x) 
            if self.position.y <= self.radius: self.velocity.y = abs(self.velocity.y) 
            if self.position.y >= HEIGHT - self.radius: self.velocity.y = -abs(self.velocity.y) 
            
            target_velocity = self.velocity.normalize()
            
        # 2. Logica de Evitare a Obstacolelor
        avoidance_force = pygame.math.Vector2(0,0)
        for obs in obstacles:
            dist = self.position.distance_to(obs.position)
            if dist < (obs.avoid_radius + self.avoid_radius_enemy):
                diff = (self.position - obs.position)
                if diff.length() > 0 and dist > 0: 
                    # Forta de respingere invers proportionala cu patratul distantei
                    avoidance_force += diff.normalize() * (1.0 / dist**2) * 80 
        
        if avoidance_force.length() > 0: 
            avoidance_force = avoidance_force.normalize()
            target_velocity += avoidance_force * 0.8 
        
        # 3. Aplică viteza finala
        final_velocity = target_velocity
        if final_velocity.length() > 0: final_velocity = final_velocity.normalize()

        self.position += final_velocity * ENEMY_SPEED
        
        # Mentine inamicul in limitele ecranului (doar pentru siguranta)
        self.position.x = max(self.radius, min(self.position.x, WIDTH - self.radius))
        self.position.y = max(self.radius, min(self.position.y, HEIGHT - self.radius))

    def draw(self):
        # Deseneaza raza de actiune ostila
        s = pygame.Surface((self.hostile_radius * 2, self.hostile_radius * 2), pygame.SRCALPHA)
        color = ENEMY_COLOR + (50,)
        pygame.draw.circle(s, color, (self.hostile_radius, self.hostile_radius), self.hostile_radius)
        screen.blit(s, (self.position.x - self.hostile_radius, self.position.y - self.hostile_radius))
        
        # Deseneaza corpul
        pygame.draw.circle(screen, ENEMY_COLOR, (int(self.position.x), int(self.position.y)), self.radius)
        # Un semn de "X" sau "minus"
        pygame.draw.line(screen, (255, 0, 0), (self.position.x - 3, self.position.y - 3), (self.position.x + 3, self.position.y + 3), 1)
        pygame.draw.line(screen, (255, 0, 0), (self.position.x - 3, self.position.y + 3), (self.position.x + 3, self.position.y - 3), 1)

    def is_attacking_doctor(self):
        # Verifica daca inamicul este in raza de actiune a doctorului
        if self.target is None:
            return False
        return self.position.distance_to(self.target.position) < self.hostile_radius
        
# Clasa Persoana/Agent participant la simulare
class Person:
    def __init__(self, state=STATE_SUSCEPTIBLE):
        self.position = pygame.math.Vector2(random.uniform(20, WIDTH-20), random.uniform(20, HEIGHT-20))
        self.velocity = pygame.math.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)).normalize()
        self.state = state
        self.days_infected = 0
        self.avoid_radius_person = 15 # Raza de evitare specifica agentului

    def move(self, quarantine_zone, obstacles):
        target_velocity = self.velocity
        speed = AGENT_SPEED
        
        # Logica de Evitare a Obstacolelor
        avoidance_force = pygame.math.Vector2(0,0)
        for obs in obstacles:
            dist = self.position.distance_to(obs.position)
            if dist < (obs.avoid_radius + self.avoid_radius_person):
                diff = (self.position - obs.position)
                if diff.length() > 0 and dist > 0: 
                    # Forta de respingere invers proportionala cu patratul distantei
                    avoidance_force += diff.normalize() * (1.0 / dist**2) * 50 
        
        if avoidance_force.length() > 0: 
            avoidance_force = avoidance_force.normalize()
            target_velocity += avoidance_force * 0.8 # Aplica forta de evitare

        # Logica de Carantină 
        if self.state == STATE_INFECTED and quarantine_zone.active:
            if quarantine_zone.rect.collidepoint(self.position.x, self.position.y):
                speed = 0.5 
                # Retinere in carantina (bazat pe margini)
                if self.position.x < quarantine_zone.rect.left + 5: target_velocity.x = 1
                if self.position.x > quarantine_zone.rect.right - 5: target_velocity.x = -1
                if self.position.y < quarantine_zone.rect.top + 5: target_velocity.y = 1
                if self.position.y > quarantine_zone.rect.bottom - 5: target_velocity.y = -1
            else:
                # Merge spre carantina
                target_velocity = (quarantine_zone.get_center() - self.position).normalize()
        else:
            # Mentine agentul in limitele ecranului
            if self.position.x < 5: target_velocity.x *= -1
            if self.position.x > WIDTH - 5: target_velocity.x *= -1
            if self.position.y < 5: target_velocity.y *= -1
            if self.position.y > HEIGHT - 5: target_velocity.y *= -1

        # Aplica viteza
        self.velocity = self.velocity.lerp(target_velocity, 0.1)
        if self.velocity.length() > 0: self.velocity = self.velocity.normalize()
        self.position += self.velocity * speed

    def update_health(self, infection_chance, recovery_chance):
        if self.state == STATE_INFECTED:
            self.days_infected += 1
            if self.days_infected > RECOVERY_TIME:
                if random.uniform(0, 100) < recovery_chance:
                    self.state = STATE_RECOVERED
                else:
                    return False # Deces
        return True

    def vaccinate(self, efficacy):
        if self.state == STATE_SUSCEPTIBLE and random.uniform(0, 100) < efficacy:
            self.state = STATE_RECOVERED

    def draw(self):
        color = SUSCEPTIBLE_COLOR
        if self.state == STATE_INFECTED: color = INFECTED_COLOR
        elif self.state == STATE_RECOVERED: color = RECOVERED_COLOR
        
        pygame.draw.circle(screen, color, (int(self.position.x), int(self.position.y)), AGENT_RADIUS)

# Clasa pentru gestionarea istoricului datelor
class HistoryManager:
    def __init__(self):
        self.frames, self.s_pop, self.i_pop, self.r_pop, self.dead_pop = [], [], [], [], []
        self.frame_count = 0
        self.total_pop_start = POPULATION_SIZE

    def log(self, agents):
        if self.frame_count % 10 == 0:
            s = sum(1 for a in agents if a.state == STATE_SUSCEPTIBLE)
            i = sum(1 for a in agents if a.state == STATE_INFECTED)
            r = sum(1 for a in agents if a.state == STATE_RECOVERED)
            d = self.total_pop_start - len(agents)

            self.frames.append(self.frame_count)
            self.s_pop.append(s); self.i_pop.append(i); self.r_pop.append(r); self.dead_pop.append(d)
        self.frame_count += 1

    def draw_mini_graph(self):
        if len(self.frames) < 2: return
        gw, gh = 200, 100
        x, y = WIDTH - gw - 10, HEIGHT - gh - 10
        pygame.draw.rect(screen, (0,0,0), (x, y, gw, gh))
        
        limit = 300
        max_p = self.total_pop_start
        
        def plot(data, col):
            pts = []
            d = data[-limit:]
            for i, v in enumerate(d):
                pts.append((x + (i/len(d))*gw, y + gh - (v/max_p)*gh))
            if len(pts) > 1: pygame.draw.lines(screen, col, False, pts, 2)

        plot(self.s_pop, SUSCEPTIBLE_COLOR)
        plot(self.i_pop, INFECTED_COLOR)
        plot(self.r_pop, RECOVERED_COLOR)

    def show_report(self):
        plt.figure(figsize=(10, 6))
        plt.stackplot(self.frames, self.i_pop, self.s_pop, self.r_pop, self.dead_pop,
                      labels=['Infected', 'Susceptible', 'Recovered', 'Dead'],
                      colors=['red', 'blue', 'green', 'black'], alpha=0.7)
        plt.title('Simulare SIR cu Doctor, Inamic, Carantină și Obstacole')
        plt.xlabel('Timp (Frame-uri)')
        plt.ylabel('Populație')
        plt.legend(loc='upper left')
        plt.grid(True, alpha=0.3)
        plt.show()

# Simularea COVID19 Principala
class Simulation:
    def __init__(self):
        # Initializare Componente Simulare
        self.quarantine = QuarantineZone(SQUARE_SIZE) 
        self.infection_zone = InfectionSquareZone(SQUARE_SIZE) # Patrat de Infectie
        self.doctor = Doctor() 
        self.enemy = EnemyDoctor(self.doctor) # Noul Inamic
        self.doctor_eliminated = False        # Starea Doctorului
        self.enemy_active = False             # NOU: Starea de activare a inamicului
        self.history = HistoryManager()
        self.running = True
        self.infection_chance = ZONE_CHANCE
        self.recovery_chance = RECOVERY_CHANCE
        self.paused = False      
        self.show_guides = False 
        self.obstacles = [Obstacle() for _ in range(INIT_OBSTACLES)] 
        self.reset_population()

    # Reseteaza populatia la starea initiala
    def reset_population(self):
        self.agents = [Person(STATE_SUSCEPTIBLE) for _ in range(POPULATION_SIZE)]
        for i in range(INIT_INFECTED): self.agents[i].state = STATE_INFECTED 
        self.history = HistoryManager()
        self.history.total_pop_start = POPULATION_SIZE
        self.doctor = Doctor() 
        self.enemy = EnemyDoctor(self.doctor) # Resetam si Inamicul
        self.doctor_eliminated = False        # Resetam starea
        self.enemy_active = False             # Resetam starea inamicului

    # Rulam simularea
    def run(self):
        while self.running:
            clock.tick(FPS)
            self.handle_input()
            if not self.paused: 
                self.update()
            self.draw()
        pygame.quit()
        self.history.show_report()

    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_q: self.quarantine.active = not self.quarantine.active # Tasta Q pentru Carantina
                elif event.key == pygame.K_i: self.infection_zone.active = not self.infection_zone.active # Tasta I pentru Zona de Infectie
                elif event.key == pygame.K_e: self.enemy_active = not self.enemy_active #Tasta E pentru Inamic
                elif event.key == pygame.K_v: 
                    for a in self.agents: 
                        if random.random() < 0.6: a.vaccinate(VACCINE_EFFICACY)
                elif event.key == pygame.K_r: self.reset_population()
                elif event.key == pygame.K_UP and not pygame.key.get_pressed()[pygame.K_DOWN] and not pygame.key.get_pressed()[pygame.K_LEFT] and not pygame.key.get_pressed()[pygame.K_RIGHT]: 
                    self.infection_chance += 0.5
                elif event.key == pygame.K_DOWN and not pygame.key.get_pressed()[pygame.K_UP] and not pygame.key.get_pressed()[pygame.K_LEFT] and not pygame.key.get_pressed()[pygame.K_RIGHT]: 
                    self.infection_chance = max(0, self.infection_chance - 0.5)
                elif event.key == pygame.K_1: self.load_scenario("SCENARIU_DOOM")
                elif event.key == pygame.K_2: self.load_scenario("SCENARIU_SURVIVAL")
                elif event.key == pygame.K_SPACE: self.paused = not self.paused
                elif event.key == pygame.K_g: self.show_guides = not self.show_guides
                elif event.key == pygame.K_b: self.obstacles.append(Obstacle()) 
        
        keys = pygame.key.get_pressed()
        if not self.doctor_eliminated: # Doctorul controleaza doar daca e in viata
            self.doctor.handle_input(keys, self.obstacles)

    def load_scenario(self, type):
        self.reset_population()
        if type == "SCENARIU_DOOM":
            self.infection_chance, self.recovery_chance = 30.0, 5.0 
            self.quarantine.active = False
            self.infection_zone.active = True 
        elif type == "SCENARIU_SURVIVAL":
            self.infection_chance, self.recovery_chance = 5.0, 95.0
            self.quarantine.active = True
            self.infection_zone.active = False 
            for a in self.agents: 
                if random.random() < 0.6: a.vaccinate(VACCINE_EFFICACY)

    def update(self):
        # 1. Miscare Agenti
        for agent in self.agents: 
            agent.move(self.quarantine, self.obstacles) 
        
        # 2. Miscare si Actualizare Inamic
        if self.enemy_active: # Ruleaza logica inamicului doar cand este activat
            self.enemy.update(self.obstacles)

            # 3. Logica Inamic vs. Doctor (Kill)
            if not self.doctor_eliminated and self.enemy.is_attacking_doctor():
                if random.uniform(0, 100) < ENEMY_KILL_CHANCE:
                    self.doctor_eliminated = True
                    self.enemy.target = None # Opreste urmarirea
        
        # 4. Logica Vindecare Doctor (Doctorul vindeca doar daca nu a fost eliminat)
        if not self.doctor_eliminated: 
            for agent in self.agents:
                if agent.state == STATE_INFECTED:
                    if agent.position.distance_to(self.doctor.position) < self.doctor.healing_radius:
                        agent.state = STATE_RECOVERED 
        
        # 5. Logica Infectare
        for agent in self.agents:
            # Infectare in Zona Patrata
            if agent.state == STATE_SUSCEPTIBLE and self.infection_zone.active:
                if self.infection_zone.check_collision(agent.position):
                    if random.uniform(0, 100) < self.infection_chance:
                        agent.state = STATE_INFECTED
                        agent.days_infected = 0
            
            # Infectare de catre Inamic (Daca Doctorul e Eliminat si Inamicul e activ)
            elif agent.state == STATE_SUSCEPTIBLE and self.doctor_eliminated and self.enemy_active:
                 if agent.position.distance_to(self.enemy.position) < self.enemy.hostile_radius:
                    if random.uniform(0, 100) < ENEMY_INFECTION_CHANCE:
                        agent.state = STATE_INFECTED
                        agent.days_infected = 0

        # 6. Actualizare Stare Sanatate
        self.agents = [a for a in self.agents if a.update_health(self.infection_chance, self.recovery_chance)]
        self.history.log(self.agents)

    def draw(self):
        screen.fill(BG_COLOR)
        if self.show_guides: 
            self.draw_guides()
        
        # Desenez Zonele Patrat
        self.quarantine.draw()
        self.infection_zone.draw() 
        
        for o in self.obstacles: o.draw() 
        
        if not self.doctor_eliminated: # Deseneaza doctorul doar daca nu e eliminat
            self.doctor.draw() 
            
        if self.enemy_active: # Deseneaza Inamicul doar daca este activ
            self.enemy.draw() 
        
        for a in self.agents: a.draw()
        
        self.draw_ui()
        self.history.draw_mini_graph()
        
        if self.paused: 
            self._draw_pause_overlay()
            
        pygame.display.flip()
    
    def _draw_pause_overlay(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill(PAUSE_OVERLAY_COLOR)
        screen.blit(overlay, (0, 0))
        
        text = PAUSE_FONT.render("PAUZA - APASA SPACE", True, QUARANTINE_COLOR)
        text_rect = text.get_rect(center=(WIDTH // 2, HEIGHT // 2))
        screen.blit(text, text_rect)

    def draw_guides(self):
        step = 100
        for x in range(0, WIDTH, step):
            pygame.draw.line(screen, GUIDE_COLOR, (x, 0), (x, HEIGHT), 1)
        for y in range(0, HEIGHT, step):
            pygame.draw.line(screen, GUIDE_COLOR, (0, y), (WIDTH, y), 1)

    def draw_ui(self):
        panel = pygame.Surface((280, 290)); panel.set_alpha(180); panel.fill((0,0,0))
        screen.blit(panel, (10, 10))
        screen.blit(TITLE_FONT.render("CONTROLS & STATUS", True, (255,255,255)), (20, 15))
        
        s = sum(1 for a in self.agents if a.state == STATE_SUSCEPTIBLE)
        i = sum(1 for a in self.agents if a.state == STATE_INFECTED)
        r = sum(1 for a in self.agents if a.state == STATE_RECOVERED)
        d = self.history.total_pop_start - len(self.agents)
        
        y = 40
        screen.blit(FONT.render(f"S: {s} | I: {i} | R: {r} | Morti: {d}", True, TEXT_COLOR), (20, y)); y+=25
        screen.blit(FONT.render(f"Rata Infect: {self.infection_chance:.1f}%", True, TEXT_COLOR), (20, y)); y+=20
        screen.blit(FONT.render(f"Rata Recup: {self.recovery_chance:.1f}%", True, TEXT_COLOR), (20, y)); y+=20
        screen.blit(FONT.render(f"Carantina [Q]: {'ON' if self.quarantine.active else 'OFF'}", True, QUARANTINE_COLOR), (20, y)); y+=20
        screen.blit(FONT.render(f"Zona Infectie [I]: {'ON' if self.infection_zone.active else 'OFF'}", True, INFECT_SQUARE_COLOR), (20, y)); y+=20
        screen.blit(FONT.render(f"Obstacole: {len(self.obstacles)}", True, OBSTACLE_COLOR), (20, y)); y+=20
        screen.blit(FONT.render("[1] Doom | [2] Survival | [V]accin", True, (255,200,0)), (20, y)); y+=20
        
        # Status Doctor/Inamic
        doctor_status = "ACTIV" if not self.doctor_eliminated else "ELIMINAT"
        doctor_color = DOCTOR_COLOR if not self.doctor_eliminated else (255, 0, 0)
        
        enemy_status = "ACTIV [E]" if self.enemy_active else "INACTIV [E]"
        if self.enemy_active:
             enemy_action = "Infecteaza!" if self.doctor_eliminated else "Bate-l pe Artur!"
        else:
             enemy_action = "Oprit"
        enemy_color = ENEMY_COLOR if self.enemy_active else (100, 100, 100)

        screen.blit(FONT.render(f"Doctor: TASTE SAGETI ({doctor_status})", True, doctor_color), (20, y)); y+=20
        screen.blit(FONT.render(f"Inamic ({enemy_status}): {enemy_action}", True, enemy_color), (20, y)); y+=20
        screen.blit(FONT.render("Pauza: [SPACE] | Ghidare: [G]", True, (0, 255, 255)), (20, y)); y+=20
        screen.blit(FONT.render("Adauga Obs: [B] | Reset: [R]", True, (150, 150, 150)), (20, y)); 


if __name__ == "__main__":
    sim = Simulation()
    sim.run()