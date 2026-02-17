import simpy
import random
import pandas as pd
import matplotlib.pyplot as plt

# --- CONFIGURARE DATE (EXTRACTE DIN ARTICOLE) ---
RANDOM_SEED = 42
NUM_DOCTORS = 2          # Resurse limitate conform studiilor de capacitate
ARRIVAL_INTERVAL = 15    # Un pacient la fiecare 15 minute (Media Poisson)
SIM_TIME = 480           # Simulam un schimb de 8 ore (480 minute)

# Timpi de tratament (in minute) conform Resursei 2
TREATMENT_TIMES = {
    1: (45, 90),  # Cod Rosu (Prioritate maxima)
    2: (20, 40),  # Cod Galben
    3: (10, 20)   # Cod Verde (Prioritate minima)
}

results = []

class EmergencyRoom:
    def __init__(self, env, num_doctors, use_priority):
        self.env = env
        # Daca use_priority e True, folosim PriorityResource
        if use_priority:
            self.doctor = simpy.PriorityResource(env, capacity=num_doctors)
        else:
            self.doctor = simpy.Resource(env, capacity=num_doctors)
        self.use_priority = use_priority

    def treat(self, patient_name, priority):
        low, high = TREATMENT_TIMES[priority]
        duration = random.randint(low, high)
        yield self.env.timeout(duration)

def patient(env, name, er, priority):
    arrival_time = env.now
    
    # In SimPy, PriorityResource foloseste valori mici pentru prioritate mare (1 = maxim)
    prio_val = priority if er.use_priority else 0
    
    with er.doctor.request(priority=prio_val) as request:
        yield request
        wait_time = env.now - arrival_time
        
        # Inregistram datele
        results.append({
            'Scenario': 'Triage' if er.use_priority else 'FIFO',
            'Patient': name,
            'Priority': priority,
            'Wait_Time': wait_time
        })
        
        yield env.process(er.treat(name, priority))

def run_emergency(env, num_doctors, use_priority):
    er = EmergencyRoom(env, num_doctors, use_priority)
    p_id = 0
    while True:
        # Sosiri tip Poisson
        yield env.timeout(random.expovariate(1.0 / ARRIVAL_INTERVAL))
        p_id += 1
        # Distributie probabilitate: 10% Rosu, 30% Galben, 60% Verde
        prio = random.choices([1, 2, 3], weights=[0.1, 0.3, 0.6])[0]
        env.process(patient(env, f'P{p_id}', er, prio))

# --- EXECUTIE SIMULARE ---
# Scenariul 1: FIFO
random.seed(RANDOM_SEED)
env = simpy.Environment()
env.process(run_emergency(env, NUM_DOCTORS, use_priority=False))
env.run(until=SIM_TIME)

# Scenariul 2: Cu Triaj
random.seed(RANDOM_SEED) # Resetam seed-ul pentru comparatie corecta
env = simpy.Environment()
env.process(run_emergency(env, NUM_DOCTORS, use_priority=True))
env.run(until=SIM_TIME)

# --- ANALIZA SI VIZUALIZARE ---
df = pd.DataFrame(results)

# Vizualizarea 1: Timpul mediu de asteptare pe categorii
plt.figure(figsize=(10, 5))
df_grouped = df.groupby(['Scenario', 'Priority'])['Wait_Time'].mean().unstack()
df_grouped.plot(kind='bar', ax=plt.gca())
plt.title('Timpul Mediu de Așteptare: FIFO vs Triaj (pe Coduri de Urgență)')
plt.ylabel('Minute')
plt.xlabel('Scenariu')
plt.legend(['Cod Roșu (Urgent)', 'Cod Galben', 'Cod Verde'])
plt.xticks(rotation=0)
plt.grid(axis='y', linestyle='--', alpha=0.7)
plt.tight_layout()
plt.show()

# Vizualizarea 2: Comparatie totala (Boxplot)
plt.figure(figsize=(8, 5))
df.boxplot(column='Wait_Time', by='Scenario')
plt.title('Distribuția Timpilor de Așteptare per Scenariu')
plt.suptitle('') # Scoate titlul automat al pandas
plt.ylabel('Minute')
plt.show()