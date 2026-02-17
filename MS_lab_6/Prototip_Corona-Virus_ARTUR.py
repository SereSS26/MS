import pygame
import random
import math
import matplotlib.pyplot as plt

pygame.init()
WIDTH, HEIGHT = 1000, 700

# Culori
BG_COLOR = (20, 20, 25)
SUSCEPTIBLE_COLOR = (50, 150, 255)
INFECTED_COLOR = (255, 50, 50)
RECOVERED_COLOR = (50, 200, 100)
QUARANTINE_COLOR = (255, 255, 0)
TEXT_COLOR = (220, 220, 220)

# Parametri Simulare (Pandemie Agresiva)
POPULATION_SIZE = 150
INIT_INFECTED = 5
AGENT_RADIUS = 5
AGENT_SPEED = 2.0

# Logica Virusului
INFECTION_RADIUS = 30          # Raza mare de infectare
INFECTION_CHANCE = 10.0        # 10% sansa per frame (foarte contagios)
RECOVERY_TIME = 600            # 10 secunde durata bolii
RECOVERY_CHANCE = 70.0         # Sansa de supravietuire
VACCINE_EFFICACY = 95.0

FPS = 60
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Simulare Epidemie (Fara Diacritice)")
clock = pygame.time.Clock()
FONT = pygame.font.SysFont("Consolas", 14, bold=True)
TITLE_FONT = pygame.font.SysFont("Arial", 18, bold=True)

# Stari
STATE_SUSCEPTIBLE = 0
STATE_INFECTED = 1
STATE_RECOVERED = 2

class QuarantineZone:
    def __init__(self, x, y, w, h):
        self.rect = pygame.Rect(x, y, w, h)
        self.active = False

    def draw(self):
        if self.active:
            s = pygame.Surface((self.rect.w, self.rect.h))
            s.set_alpha(50)
            s.fill(QUARANTINE_COLOR)
            screen.blit(s, (self.rect.x, self.rect.y))
            pygame.draw.rect(screen, QUARANTINE_COLOR, self.rect, 2)
            screen.blit(FONT.render("CARANTINA", True, QUARANTINE_COLOR), (self.rect.x + 5, self.rect.y + 5))

    def get_center(self):
        return pygame.math.Vector2(self.rect.centerx, self.rect.centery)

class Person:
    def __init__(self, state=STATE_SUSCEPTIBLE):
        self.position = pygame.math.Vector2(random.uniform(20, WIDTH-20), random.uniform(20, HEIGHT-20))
        self.velocity = pygame.math.Vector2(random.uniform(-1, 1), random.uniform(-1, 1)).normalize()
        self.state = state
        self.days_infected = 0

    def move(self, quarantine_zone):
        target_velocity = self.velocity
        speed = AGENT_SPEED

        # Logica de carantina pentru infectati
        if self.state == STATE_INFECTED and quarantine_zone.active:
            if quarantine_zone.rect.collidepoint(self.position.x, self.position.y):
                speed = 0.5 # Incetineste in carantina
                # Ricoseu interior
                if self.position.x < quarantine_zone.rect.left + 5: target_velocity.x = 1
                if self.position.x > quarantine_zone.rect.right - 5: target_velocity.x = -1
                if self.position.y < quarantine_zone.rect.top + 5: target_velocity.y = 1
                if self.position.y > quarantine_zone.rect.bottom - 5: target_velocity.y = -1
            else:
                # Atractie spre carantina
                target_velocity = (quarantine_zone.get_center() - self.position).normalize()
        else:
            # Ricoseu pereti ecran
            if self.position.x < 5: target_velocity.x *= -1
            if self.position.x > WIDTH - 5: target_velocity.x *= -1
            if self.position.y < 5: target_velocity.y *= -1
            if self.position.y > HEIGHT - 5: target_velocity.y *= -1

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

class Simulation:
    def __init__(self):
        self.quarantine = QuarantineZone(WIDTH-250, HEIGHT-250, 200, 200)
        self.history = HistoryManager()
        self.running = True
        self.infection_chance = INFECTION_CHANCE
        self.recovery_chance = RECOVERY_CHANCE
        self.reset_population()

    def reset_population(self):
        self.agents = [Person(STATE_SUSCEPTIBLE) for _ in range(POPULATION_SIZE)]
        for i in range(INIT_INFECTED): self.agents[i].state = STATE_INFECTED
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
                if event.key == pygame.K_q: self.quarantine.active = not self.quarantine.active
                elif event.key == pygame.K_v: 
                    for a in self.agents: 
                        if random.random() < 0.6: a.vaccinate(VACCINE_EFFICACY)
                elif event.key == pygame.K_r: self.reset_population()
                elif event.key == pygame.K_UP: self.infection_chance += 0.5
                elif event.key == pygame.K_DOWN: self.infection_chance = max(0, self.infection_chance - 0.5)
                elif event.key == pygame.K_1: self.load_scenario("DOOM")
                elif event.key == pygame.K_2: self.load_scenario("SURVIVAL")

    def load_scenario(self, type):
        self.reset_population()
        if type == "DOOM":
            self.infection_chance, self.recovery_chance = 20.0, 5.0
            self.quarantine.active = False
        elif type == "SURVIVAL":
            self.infection_chance, self.recovery_chance = 1.0, 95.0
            self.quarantine.active = True
            for a in self.agents: 
                if random.random() < 0.6: a.vaccinate(VACCINE_EFFICACY)

    def update(self):
        for agent in self.agents: agent.move(self.quarantine)
        
        susceptible = [a for a in self.agents if a.state == STATE_SUSCEPTIBLE]
        infected = [a for a in self.agents if a.state == STATE_INFECTED]
        for s in susceptible: s.check_contact(infected, self.infection_chance)

        self.agents = [a for a in self.agents if a.update_health(self.infection_chance, self.recovery_chance)]
        self.history.log(self.agents)

    def draw(self):
        screen.fill(BG_COLOR)
        self.quarantine.draw()
        for a in self.agents: a.draw()
        self.draw_ui()
        self.history.draw_mini_graph()
        pygame.display.flip()

    def draw_ui(self):
        panel = pygame.Surface((280, 160)); panel.set_alpha(180); panel.fill((0,0,0))
        screen.blit(panel, (10, 10))
        screen.blit(TITLE_FONT.render("CONTROLS", True, (255,255,255)), (20, 15))
        
        s = sum(1 for a in self.agents if a.state == STATE_SUSCEPTIBLE)
        i = sum(1 for a in self.agents if a.state == STATE_INFECTED)
        r = sum(1 for a in self.agents if a.state == STATE_RECOVERED)
        d = self.history.total_pop_start - len(self.agents)
        
        y = 40
        screen.blit(FONT.render(f"S: {s} | I: {i} | R: {r} | Morti: {d}", True, TEXT_COLOR), (20, y)); y+=25
        screen.blit(FONT.render(f"Rata Infect: {self.infection_chance:.1f}%", True, TEXT_COLOR), (20, y)); y+=20
        screen.blit(FONT.render(f"Rata Recup: {self.recovery_chance:.1f}%", True, TEXT_COLOR), (20, y)); y+=20
        screen.blit(FONT.render(f"Carantina: {'ON' if self.quarantine.active else 'OFF'}", True, QUARANTINE_COLOR), (20, y)); y+=20
        screen.blit(FONT.render("[1] Doom | [2] Survival | [V]accin", True, (255,200,0)), (20, y))

if __name__ == "__main__":
    sim = Simulation()
    sim.run()