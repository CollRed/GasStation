import simpy
from core.constants import PRICES, CRITICAL_LEVEL
from utils.logger import log

class BigGasStation:
    def __init__(self, env, station_id, shared_dispatcher, num_columns=4):
        self.env = env
        self.columns = simpy.Resource(env, capacity=num_columns)

        self.fuel = {
            "AI-92": 30000,
            "AI-95": 16000,
            "AI-98": 16000,
            "DT": 30000
        }

        self.max_fuel = {
            "AI-92": 42000,
            "AI-95": 42000,
            "AI-98": 42000,
            "DT": 42000
        }
        self.critical_level = {
            ft: self.max_fuel[ft] * CRITICAL_LEVEL
            for ft in self.fuel
        }

        self.prices = PRICES
        self.profit = 0
        self.station_id = station_id
        self.serviced_clients = 0

        self.supply_log = []
        self.shared_dispatcher = shared_dispatcher
        self.is_waiting_delivery = False
        self.critical_fuel_type = None

        env.process(self.critical_supply_process())

    def serve(self, client):
        with self.columns.request() as req:
            yield req
            yield self.env.timeout(client.service_time)

            fuel_type = client.fuel_type
            volume = client.volume
            available = self.fuel[fuel_type]

            log(f"[АЗС #{self.station_id}] Клиент хочет {volume:.1f} л {fuel_type}", self.env)

            if available >= volume:
                self.fuel[fuel_type] -= volume
                revenue = volume * self.prices[fuel_type]
                self.profit += revenue
                self.serviced_clients += 1
                log(f"[АЗС #{self.station_id}] Заправлено {volume:.1f} л {fuel_type}. "
                    f"Остаток: {self.fuel[fuel_type]:.1f} л", self.env)
            else:
                log(f"[АЗС #{self.station_id}] Недостаточно {fuel_type}. Осталось: {available:.1f} л", self.env)

    def log_delivery(self, amount, fuel_type, reason):
        self.supply_log.append((self.env.now, amount, reason, 1))

    def critical_supply_process(self):
        while True:
            yield self.env.timeout(0.5)

            for ft in self.fuel:
                threshold = self.critical_level[ft]
                if self.fuel[ft] < threshold:
                    if not self.is_waiting_delivery:
                        self.critical_fuel_type = ft
                        log(f"[АЗС #{self.station_id}] Критический уровень топлива! {ft}, "
                            f"осталось {self.fuel[ft]:.1f} л (< {threshold:.1f} л)", self.env)
                        self.shared_dispatcher.request_critical(self)
                    break

    def scheduled_supply_process(self, interval):
        while True:
            yield self.env.timeout(interval)
            if not self.is_waiting_delivery:
                log(f"[АЗС #{self.station_id}] Плановая проверка", self.env)
                self.shared_dispatcher.request_scheduled(self)
