import pygame
import random
import math
import matplotlib.pyplot as plt

# ====================================================================
# 🎨 CONSTANTE DE SIMULARE ȘI GRAFICĂ
# ====================================================================

pygame.init()
WIDTH, HEIGHT = 1000, 700

# Culori
BG_COLOR = (20, 20, 30)
ZONE_BORDER_COLOR = (100, 100, 150) 
CHANNEL_OPEN_COLOR = (120, 120, 180) 
CHANNEL_CLOSED_COLOR = (255, 50, 50) 
QUARANTINE_COLOR = (255, 255, 0)
SUSCEPTIBLE_COLOR = (50, 150, 255)
INFECTED_COLOR = (255, 50, 50)
RECOVERED_COLOR = (50, 200, 100)
TEXT_COLOR = (220, 220, 220)

DOCTOR_COLOR = (100, 200, 255) 
DOCTOR_AURA_COLOR = (255, 255, 255, 80) 
INFECTION_SOURCE_COLOR = (150, 100, 50) # NOU: Maro pentru sursa de infecție

# Parametri Simulare
POPULATION_SIZE = 150
INIT_INFECTED = 5
AGENT_RADIUS = 5
AGENT_SPEED = 2.0
BOUNCE_FORCE = 0.5 

# Logica Virusului
INFECTION_RADIUS = 30
INFECTION_CHANCE = 10.0
RECOVERY_TIME = 600
RECOVERY_CHANCE = 70.0
VACCINE_EFFICACY = 95.0

# Logica Doctor
NUM_DOCTORS = 1 
DOCTOR_SPEED = 2.5 
HEALING_RADIUS = 40 
HEALING_CHANCE = 80.0 

# NOU: Logica Sursei de Infecție
INFECTION_SOURCE_RADIUS = 50       # Raza de acțiune a sursei
INFECTION_SOURCE_CHANCE = 15.0     # Șansa de infecție din sursă (%)
MAX_INFECTION_SOURCES = 5          # Număr maxim de surse pe hartă

FPS = 60
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Simulare Epidemie: Sursă de Infecție")
clock = pygame.time.Clock()
FONT = pygame.font.SysFont("Consolas", 14, bold=True)
TITLE_FONT = pygame.font.SysFont("Arial", 18, bold=True)

# Stari
STATE_SUSCEPTIBLE = 0
STATE_INFECTED = 1
STATE_RECOVERED = 2

# ====================================================================
# 🗺️ CLASE PENTRU MAPĂ ZONALĂ
# ====================================================================

class MapZone:
    """Clasa de baza pentru o zona dreptunghiulara."""
    def __init__(self, x, y, w, h, name=""):
        self.rect = pygame.Rect(x, y, w, h)
        self.name = name

    def draw(self):
        pygame.draw.rect(screen, ZONE_BORDER_COLOR, self.rect, 1)
        text_surf = FONT.render(self.name, True, ZONE_BORDER_COLOR)
        screen.blit(text_surf, (self.rect.x + 5, self.rect.y + 5))

class Channel:
    """Clasa pentru a gestiona peretele (bariera) dintre zone."""
    def __init__(self, x, y, w, h, name):
        self.rect = pygame.Rect(x, y, w, h)
        self.closed = False
        self.name = name
        self.width = 10 

    def toggle(self):
        self.closed = not self.closed

    def draw(self):
        color = CHANNEL_CLOSED_COLOR if self.closed else CHANNEL_OPEN_COLOR
        
        pygame.draw.rect(screen, color, self.rect, 0)
        
        if self.closed:
            pygame.draw.rect(screen, CHANNEL_CLOSED_COLOR, self.rect, 0)
            
        text_status = "INCHIS" if self.closed else "DESCHIS"
        text_color = TEXT_COLOR
        text_surf = FONT.render(f"{self.name}: {text_status}", True, text_color)
        
        if self.rect.width > self.rect.height: 
             screen.blit(text_surf, (self.rect.x + 5, self.rect.y - 15))
        else: 
             screen.blit(text_surf, (self.rect.centerx - text_surf.get_width() // 2, self.rect.y + 5))

class InfectionSource: # NOU: Clasa Sursă de Infecție
    def __init__(self):
        self.position = pygame.math.Vector2(random.uniform(50, WIDTH-50), random.uniform(50, HEIGHT-50))
        self.radius = INFECTION_SOURCE_RADIUS
        self.infection_chance = INFECTION_SOURCE_CHANCE

    def draw(self):
        # Desenează aura de infecție (semitransparent)
        aura_surface = pygame.Surface((self.radius * 2, self.radius * 2), pygame.SRCALPHA)
        pygame.draw.circle(aura_surface, (150, 100, 50, 50), (self.radius, self.radius), self.radius)
        screen.blit(aura_surface, (int(self.position.x - self.radius), int(self.position.y - self.radius)))
        
        # Desenează centrul (maro solid)
        pygame.draw.circle(screen, INFECTION_SOURCE_COLOR, (int(self.position.x), int(self.position.y)), 5)


# ====================================================================
# 🧍 CLASE PERSON ȘI DOCTOR
# ====================================================================

class Person:
    def __init__(self, state=STATE_SUSCEPTIBLE):
        self.position = pygame.math.Vector2(random.uniform(30, WIDTH-30), random.uniform(30, HEIGHT-30))
        self.velocity = pygame.math.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)).normalize()
        self.state = state
        self.days_infected = 0

    def move(self, zones, channels, speed_mult=1.0):
        target_velocity = self.velocity
        speed = AGENT_SPEED * speed_mult
        
        if self.position.x < 5: target_velocity.x = 1
        if self.position.x > WIDTH - 5: target_velocity.x = -1
        if self.position.y < 5: target_velocity.y = 1
        if self.position.y > HEIGHT - 5: target_velocity.y = -1

        for channel in channels:
            if channel.closed:
                if channel.rect.collidepoint(self.position.x, self.position.y):
                    if channel.rect.width > channel.rect.height: 
                        target_velocity.y = 1 if self.position.y < channel.rect.centery else -1
                        target_velocity.x += random.uniform(-0.1, 0.1) 
                    else: 
                        target_velocity.x = 1 if self.position.x < channel.rect.centerx else -1
                        target_velocity.y += random.uniform(-0.1, 0.1)
                        
                    speed = AGENT_SPEED * 5 * speed_mult 
        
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
                    return False # Decedat
        return True

    def check_contact(self, others, infection_chance):
        if self.state == STATE_SUSCEPTIBLE:
            for other in others:
                if other.state == STATE_INFECTED:
                    if self.position.distance_to(other.position) < INFECTION_RADIUS:
                        if random.uniform(0, 100) < infection_chance:
                            self.state = STATE_INFECTED
                            self.days_infected = 0
                            break

    def check_infection_source(self, sources): # NOU: Verificare surse de infecție
        if self.state == STATE_SUSCEPTIBLE:
            for source in sources:
                if self.position.distance_to(source.position) < source.radius:
                    if random.uniform(0, 100) < source.infection_chance:
                        self.state = STATE_INFECTED
                        self.days_infected = 0
                        break

    def vaccinate(self, efficacy):
        if self.state == STATE_SUSCEPTIBLE and random.uniform(0, 100) < efficacy:
            self.state = STATE_RECOVERED

    def draw(self):
        color = SUSCEPTIBLE_COLOR
        if self.state == STATE_INFECTED: color = INFECTED_COLOR
        elif self.state == STATE_RECOVERED: color = RECOVERED_COLOR
        
        pygame.draw.circle(screen, color, (int(self.position.x), int(self.position.y)), AGENT_RADIUS)
        if self.state == STATE_INFECTED:
             pygame.draw.circle(screen, (255, 50, 50), (int(self.position.x), int(self.position.y)), INFECTION_RADIUS, 1)

class Doctor(Person):
    def __init__(self):
        super().__init__(STATE_RECOVERED) 
        self.position = pygame.math.Vector2(random.uniform(30, WIDTH-30), random.uniform(30, HEIGHT-30))
        self.healed_count = 0 

    def heal_agents(self, agents, healing_radius, healing_chance):
        for agent in agents:
            if agent.state == STATE_INFECTED:
                if self.position.distance_to(agent.position) < healing_radius:
                    if random.uniform(0, 100) < healing_chance:
                        agent.state = STATE_RECOVERED
                        agent.days_infected = 0
                        self.healed_count += 1

    def draw(self):
        aura_surface = pygame.Surface((HEALING_RADIUS * 2, HEALING_RADIUS * 2), pygame.SRCALPHA)
        pygame.draw.circle(aura_surface, DOCTOR_AURA_COLOR, (HEALING_RADIUS, HEALING_RADIUS), HEALING_RADIUS)
        screen.blit(aura_surface, (int(self.position.x - HEALING_RADIUS), int(self.position.y - HEALING_RADIUS)))
        
        pygame.draw.circle(screen, DOCTOR_COLOR, (int(self.position.x), int(self.position.y)), AGENT_RADIUS + 2)
        pygame.draw.line(screen, (255, 255, 255), 
                         (int(self.position.x) - 3, int(self.position.y)), 
                         (int(self.position.x) + 3, int(self.position.y)), 2)
        pygame.draw.line(screen, (255, 255, 255), 
                         (int(self.position.x), int(self.position.y) - 3), 
                         (int(self.position.x), int(self.position.y) + 3), 2)


# ====================================================================
# 📊 CLASE UTILITY (HISTORY)
# ====================================================================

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
        plt.legend(loc='upper left')
        plt.show()

# ====================================================================
# 🧪 CLASA SIMULATION
# ====================================================================

class Simulation:
    def __init__(self):
        self.history = HistoryManager()
        self.running = True
        self.infection_chance = INFECTION_CHANCE
        self.recovery_chance = RECOVERY_CHANCE
        self.infection_sources = [] # NOU: Sursă de infecție
        self.setup_map()
        self.reset_population()

    def setup_map(self):
        wall_thickness = 10
        
        zone_w = WIDTH / 2 - 15
        zone_h = HEIGHT / 2 - 15
        
        self.zones = [
            MapZone(10, 10, zone_w, zone_h, "Z1 Top-Left"),
            MapZone(WIDTH / 2 + 5, 10, zone_w, zone_h, "Z2 Top-Right"),
            MapZone(10, HEIGHT / 2 + 5, zone_w, zone_h, "Z3 Bottom-Left"),
            MapZone(WIDTH / 2 + 5, HEIGHT / 2 + 5, zone_w, zone_h, "Z4 Bottom-Right")
        ]
        
        self.channels = [
            Channel(WIDTH / 2 - wall_thickness / 2, 0, wall_thickness, HEIGHT, "W1 Vertical"),
            Channel(0, HEIGHT / 2 - wall_thickness / 2, WIDTH, wall_thickness, "W2 Orizontal")
        ]
        
    def reset_population(self):
        self.agents = [Person(STATE_SUSCEPTIBLE) for _ in range(POPULATION_SIZE)]
        for i in range(INIT_INFECTED): self.agents[i].state = STATE_INFECTED
        
        self.doctors = [Doctor() for _ in range(NUM_DOCTORS)] 
        self.infection_sources = [] # Resetăm sursele
        
        self.history = HistoryManager()
        self.history.total_pop_start = POPULATION_SIZE

    def run(self):
        while self.running:
            clock.tick(FPS)
            self.handle_input()
            self.update()
            self.draw()
        pygame.quit()
        self.history.show_report()

    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT: self.running = False
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_k: 
                    self.channels[0].toggle()
                elif event.key == pygame.K_l:
                    self.channels[1].toggle()
                
                elif event.key == pygame.K_v: 
                    for a in self.agents: 
                        if random.random() < 0.6: a.vaccinate(VACCINE_EFFICACY)
                elif event.key == pygame.K_r: self.reset_population()
                elif event.key == pygame.K_UP: self.infection_chance += 0.5
                elif event.key == pygame.K_DOWN: self.infection_chance = max(0, self.infection_chance - 0.5)

    def manage_sources(self): # NOU: Metoda pentru a genera surse de infecție
        if len(self.infection_sources) < MAX_INFECTION_SOURCES and random.randint(0, 100) < 3: # 3% șansă
            self.infection_sources.append(InfectionSource())

    def update(self):
        self.manage_sources() # Generează surse
        
        # Mișcă agenții normali
        for agent in self.agents: 
            agent.move(self.zones, self.channels) 
            agent.check_infection_source(self.infection_sources) # Verifică infecția de la surse
        
        # Mișcă doctorii și vindecă
        for doctor in self.doctors:
            doctor.move(self.zones, self.channels, DOCTOR_SPEED / AGENT_SPEED)
            doctor.heal_agents(self.agents, HEALING_RADIUS, HEALING_CHANCE)
            
        susceptible = [a for a in self.agents if a.state == STATE_SUSCEPTIBLE]
        infected = [a for a in self.agents if a.state == STATE_INFECTED]
        
        # Infecția standard (Agent la Agent)
        for s in susceptible: s.check_contact(infected, self.infection_chance)

        self.agents = [a for a in self.agents if a.update_health(self.infection_chance, self.recovery_chance)]
        self.history.log(self.agents)

    def draw(self):
        screen.fill(BG_COLOR)
        
        for zone in self.zones: zone.draw()
        for channel in self.channels: channel.draw()
        
        # Desenează sursele de infecție
        for source in self.infection_sources: source.draw()

        for a in self.agents: a.draw()
        for doctor in self.doctors: doctor.draw() 
        
        self.draw_ui()
        self.history.draw_mini_graph()
        pygame.display.flip()

    def draw_ui(self):
        panel = pygame.Surface((300, 260)); panel.set_alpha(180); panel.fill((0,0,0))
        screen.blit(panel, (10, 10))
        screen.blit(TITLE_FONT.render("CONTROL SIMULARE", True, (255,255,255)), (20, 15))
        
        s = sum(1 for a in self.agents if a.state == STATE_SUSCEPTIBLE)
        i = sum(1 for a in self.agents if a.state == STATE_INFECTED)
        r = sum(1 for a in self.agents if a.state == STATE_RECOVERED)
        d = self.history.total_pop_start - len(self.agents)
        
        y = 40
        screen.blit(FONT.render(f"S: {s} | I: {i} | R: {r} | Morti: {d}", True, TEXT_COLOR), (20, y)); y+=25
        screen.blit(FONT.render(f"Rata Infect: {self.infection_chance:.1f}%", True, TEXT_COLOR), (20, y)); y+=20
        screen.blit(FONT.render(f"Rata Recup: {self.recovery_chance:.1f}%", True, TEXT_COLOR), (20, y)); y+=20

        w1_status = "INCHIS" if self.channels[0].closed else "DESCHIS"
        w2_status = "INCHIS" if self.channels[1].closed else "DESCHIS"
        w1_color = CHANNEL_CLOSED_COLOR if self.channels[0].closed else QUARANTINE_COLOR
        w2_color = CHANNEL_CLOSED_COLOR if self.channels[1].closed else QUARANTINE_COLOR

        screen.blit(FONT.render(f"[K] Vertical (W1): {w1_status}", True, w1_color), (20, y)); y+=20
        screen.blit(FONT.render(f"[L] Orizontal (W2): {w2_status}", True, w2_color), (20, y)); y+=20
        
        # Informații Doctor & Surse
        total_healed = sum(d.healed_count for d in self.doctors)
        screen.blit(FONT.render(f"Doctori Vindecați: {total_healed}", True, DOCTOR_COLOR), (20, y)); y+=15
        screen.blit(FONT.render(f"Surse Infecție: {len(self.infection_sources)}", True, INFECTION_SOURCE_COLOR), (20, y)); y+=20

        screen.blit(FONT.render("[R] Reset | [V] Vaccinare", True, (255,200,0)), (20, y))

if __name__ == "__main__":
    sim = Simulation()
    sim.run()