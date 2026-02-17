import simpy
import random
import matplotlib.pyplot as plt
import numpy as np

# --- PARAMETRI DIN STUDII ---
RANDOM_SEED = 2025
SIM_TIME = 600           # Minute simulate (10 ore)
MEAN_ARRIVAL = 1.5       # O masina la 1.5 min (Flux mediu)
HIGH_TRAFFIC_ARRIVAL = 0.4 # O masina la 24 sec (Ora de varf)
ROAD_CAPACITY = 30       # Capacitate tronson (vehicule/km)
BASE_TRAVEL_TIME = 40    # Minute (Viteza maxima admisa)

# Probabilitatea de incetinire aleatorie (Nagel-Schreckenberg)
P_SLOWDOWN = 0.2         

class HighwaySimulation:
    def __init__(self, env, capacity):
        self.env = env
        self.road = simpy.Resource(env, capacity)
        self.data = {
            'times': [], 
            'waits': [], 
            'density': [], 
            'timestamps': []
        }

    def vehicle(self, v_id):
        arrival = self.env.now
        
        # 1. Faza de Acces (Sincronizare)
        with self.road.request() as request:
            yield request
            
            wait = self.env.now - arrival
            self.data['waits'].append(wait)
            
            # 2. Dinamica Deplasarii (Modelul Nagel-Schreckenberg)
            # Calculam factorul de aglomerare
            density_factor = self.road.count / ROAD_CAPACITY
            
            # Incetinire aleatorie conform Sursa 1
            random_slow = 5 if random.random() < P_SLOWDOWN else 0
            
            # Modelul IDM (Modelul Jucatorului Inteligent)
            # Timpul creste exponential cand densitatea depaseste 70%
            congestion_delay = 0
            if density_factor > 0.7:
                congestion_delay = (density_factor ** 2) * 30 
            
            travel_duration = BASE_TRAVEL_TIME + congestion_delay + random_slow
            
            yield self.env.timeout(travel_duration)
            
            self.data['times'].append(self.env.now - arrival)
            self.data['density'].append(self.road.count)
            self.data['timestamps'].append(self.env.now)

def traffic_generator(env, highway, arrival_interval):
    v_id = 0
    while True:
        # Sosiri conform distributiei exponentiale
        yield env.timeout(random.expovariate(1.0 / arrival_interval))
        v_id += 1
        env.process(highway.vehicle(v_id))

# --- RULARE SCENARII ---
def run_scenario(arrival_rate, title):
    random.seed(RANDOM_SEED)
    env = simpy.Environment()
    highway = HighwaySimulation(env, ROAD_CAPACITY)
    env.process(traffic_generator(env, highway, arrival_rate))
    env.run(until=SIM_TIME)
    return highway

print("Simulare în curs...")
scenariu_liber = run_scenario(MEAN_ARRIVAL, "Flux Liber")
scenariu_varf = run_scenario(HIGH_TRAFFIC_ARRIVAL, "Ora de Varf")

# --- VIZUALIZARE (2 Ploturi complexe) ---
plt.figure(figsize=(14, 6))

# Plot 1: Timpul total de tranzit vs. Ora sosirii
plt.subplot(1, 2, 1)
plt.scatter(scenariu_liber.data['timestamps'], scenariu_liber.data['times'], 
            alpha=0.5, label='Flux Liber (1.5 min interval)', color='teal')
plt.scatter(scenariu_varf.data['timestamps'], scenariu_varf.data['times'], 
            alpha=0.5, label='Ora de Varf (0.4 min interval)', color='crimson')
plt.axhline(y=BASE_TRAVEL_TIME, color='black', linestyle='--', label='Timp Ideal')
plt.title("Analiza Timpului de Tranzit (IDM & Kerner Theory)")
plt.xlabel("Timp Simulat (Minute)")
plt.ylabel("Durata Calatoriei (Minute)")
plt.legend()

# Plot 2: Histogramă Densitate (Nagel-Schreckenberg)
plt.subplot(1, 2, 2)
plt.hist(scenariu_liber.data['density'], bins=15, alpha=0.6, label='Densitate Flux Liber', color='teal')
plt.hist(scenariu_varf.data['density'], bins=15, alpha=0.6, label='Densitate Ora de Varf', color='crimson')
plt.title("Distribuția Densității Vehiculelor pe Tronson")
plt.xlabel("Număr Vehicule simultane")
plt.ylabel("Frecvență")
plt.legend()

plt.tight_layout()
plt.show()