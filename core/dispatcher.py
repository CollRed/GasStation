import random
import simpy
from core.client import Client

def client_generator(env, station):

    env.process(generate_light_clients(env, station))

    env.process(generate_truck_clients(env, station))

def generate_light_clients(env, station):
    while True:
        interval = random.uniform(0, 5) / 60
        yield env.timeout(interval)

        fuel_type = random.choice(["AI-92", "AI-95", "AI-98", "DT"])
        volume = random.uniform(10, 50)
        service_time = random.uniform(2, 4) / 60
        client = Client(env, fuel_type, volume, service_time, station)
        env.process(station.serve(client))


def generate_truck_clients(env, station):
    while True:
        interval = random.uniform(0, 12) / 60
        yield env.timeout(interval)

        fuel_type = random.choice(["AI-92", "DT"])
        volume = random.uniform(30, 300)
        service_time = random.uniform(5, 8) / 60
        truck = Client(env, fuel_type, volume, service_time, station)
        env.process(station.serve(truck))

