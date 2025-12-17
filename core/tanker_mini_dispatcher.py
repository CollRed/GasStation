import simpy
from utils.logger import log

SECTION_CAPACITY = 6000
MAX_SECTIONS_PER_TRIP = 2


class SharedTankerManager:
    def __init__(self, env, stations, interval=4):
        self.env = env
        self.stations = stations
        self.interval = interval

        self.requests = simpy.Store(env)
        self.schedule = simpy.Store(env)

        self.calls_critical = 0
        self.calls_scheduled = 0
        self.trips_log = []

        self.trip_in_progress = False

        env.process(self.run_scheduler())
        env.process(self.handle_requests())
        env.process(self.handle_schedule())

    def request_critical(self, station):
        if not station.is_waiting_delivery:
            log(f"Критический вызов от АЗС #{station.station_id}", self.env)
            self.calls_critical += 1
            self.requests.put(station)
            station.is_waiting_delivery = True
        else:
            log(f"Критика проигнорирована — АЗС #{station.station_id} уже ждёт", self.env)

    def request_scheduled(self, station):
        if not station.is_waiting_delivery:
            self.calls_scheduled += 1
            self.schedule.put(station)
            station.is_waiting_delivery = True

    def run_scheduler(self):
        while True:
            yield self.env.timeout(self.interval)
            log("Плановая проверка всех АЗС", self.env)
            for s in self.stations:
                if not s.is_waiting_delivery and self.station_has_free_section(s):
                    self.request_scheduled(s)

    def handle_requests(self):
        while True:
            station = yield self.requests.get()
            if not self.trip_in_progress:
                self.trip_in_progress = True
                yield self.env.process(self.make_trip(priority_station=station))
                self.trip_in_progress = False

    def handle_schedule(self):
        while True:
            station = yield self.schedule.get()
            if not self.trip_in_progress:
                self.trip_in_progress = True
                yield self.env.process(self.make_trip(priority_station=station))
                self.trip_in_progress = False

    def make_trip(self, priority_station=None):
        used = 0
        delivered_info = []
        visited = set()

        if priority_station and self.station_has_free_section(priority_station):
            added = self.try_fill_station(priority_station, delivered_info, used)
            used += added
            visited.add(priority_station.station_id)
            if added > 0:
                priority_station.is_waiting_delivery = False

        if used < MAX_SECTIONS_PER_TRIP:
            for s in self.stations:
                if s.station_id in visited:
                    continue
                if self.station_has_free_section(s):
                    added = self.try_fill_station(s, delivered_info, used)
                    used += added
                    visited.add(s.station_id)
                    if added > 0:
                        s.is_waiting_delivery = False
                if used >= MAX_SECTIONS_PER_TRIP:
                    break

        if delivered_info:
            log(f"Рейс завершён ({used} секц.):\n  " + "\n  ".join(delivered_info), self.env)
            self.trips_log.append({
                "time": self.env.now,
                "used_sections": used,
                "stations": delivered_info.copy(),
                "total_liters": used * SECTION_CAPACITY
            })
        else:
            log("Бензовоз не нашёл куда доставить топливо", self.env)
            for station in self.stations:
                if station.station_id in visited and station.is_waiting_delivery:
                    station.is_waiting_delivery = False
                    log(f"Сброс ожидания доставки для АЗС #{station.station_id}", self.env)

        yield self.env.timeout(0)

    def station_has_free_section(self, station):
        for ft in ["AI-92", "AI-95"]:
            free = station.max_fuel[ft] - station.fuel[ft]
            if free >= SECTION_CAPACITY:
                return True
        return False

    def try_fill_station(self, station, delivered_info, current_used):
        used_now = 0
        for fuel_type in ["AI-92", "AI-95"]:
            while current_used + used_now < MAX_SECTIONS_PER_TRIP:
                free = station.max_fuel[fuel_type] - station.fuel[fuel_type]
                if free < SECTION_CAPACITY:
                    break
                station.fuel[fuel_type] += SECTION_CAPACITY
                delivered_info.append(f"АЗС #{station.station_id}: {fuel_type} — {SECTION_CAPACITY} л")
                station.need_critical_supply = False
                used_now += 1
        return used_now