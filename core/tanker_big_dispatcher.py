import simpy
from utils.logger import log

SECTION_CAPACITY = 6000
MAX_TANKER_SECTIONS = 4

class SharedTankerBigManager:
    def __init__(self, env, stations, interval=6):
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
            self.calls_critical += 1
            log(f"Критическая доставка поставлена в очередь от АЗС #{station.station_id}", self.env)
            self.requests.put(station)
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
                if not s.is_waiting_delivery and self.count_needed_sections(s) > 0:
                    self.schedule.put(s)
                    s.is_waiting_delivery = True

    def handle_requests(self):
        while True:
            station = yield self.requests.get()
            if not self.trip_in_progress:
                self.trip_in_progress = True
                priority_fuel = getattr(station, "critical_fuel_type", None)
                yield self.env.process(self.make_trip(priority_station=station, priority_fuel=priority_fuel))
                self.trip_in_progress = False

    def handle_schedule(self):
        while True:
            station = yield self.schedule.get()
            if not self.trip_in_progress:
                self.trip_in_progress = True
                yield self.env.process(self.make_trip(priority_station=station, is_scheduled=True))
                self.trip_in_progress = False

    def make_trip(self, priority_station=None, priority_fuel=None, is_scheduled=False):
        used = 0
        delivered_info = []
        visited = set()

        stations_to_check = []

        if priority_station and self.count_needed_sections(priority_station) > 0:
            stations_to_check.append(priority_station)

        for s in self.stations:
            if s != priority_station and self.count_needed_sections(s) > 0:
                stations_to_check.append(s)

        total_needed_sections = sum(self.count_needed_sections(s) for s in stations_to_check)
        if total_needed_sections == 0:
            log("Нет потребностей в доставке — рейс отменён", self.env)
            if priority_station:
                priority_station.is_waiting_delivery = False
                priority_station.need_critical_supply = False
            yield self.env.timeout(0)
            return

        tanker_capacity = self.choose_tanker_size(total_needed_sections)

        for s in stations_to_check:
            if used >= tanker_capacity:
                break
            added = self.try_fill_station(s, delivered_info, used, tanker_capacity)
            if added > 0:
                used += added
                s.is_waiting_delivery = False
                s.need_critical_supply = False
                visited.add(s.station_id)

        if delivered_info:
            log(f"Рейс завершён — бензовоз {tanker_capacity}-секц. "
                f"({used}/{tanker_capacity} секц. использовано):\n  " +
                "\n  ".join(delivered_info), self.env)

            self.trips_log.append({
                "time": self.env.now,
                "used_sections": used,
                "tanker_capacity": tanker_capacity,
                "stations": delivered_info.copy(),
                "total_liters": used * SECTION_CAPACITY,
                "is_scheduled": is_scheduled
            })
        else:
            log("Бензовоз не нашёл куда доставить топливо", self.env)
            for s in stations_to_check:
                s.is_waiting_delivery = False
                log(f"Сброс ожидания для АЗС #{s.station_id}", self.env)

        yield self.env.timeout(0)

    def choose_tanker_size(self, required_sections):
        if required_sections <= 2:
            return 2
        elif required_sections <= 3:
            return 3
        else:
            return 4

    def count_needed_sections(self, station):
        count = 0
        for ft in ["AI-92", "AI-95", "AI-98", "DT"]:
            free = station.max_fuel[ft] - station.fuel[ft]
            count += free // SECTION_CAPACITY
        return int(count)

    def try_fill_station(self, station, delivered_info, current_used, max_sections, priority_fuel=None):
        used_now = 0

        fuel_order = []
        if priority_fuel:
            fuel_order.append(priority_fuel)
        fuel_order += [ft for ft in ["AI-92", "AI-95", "AI-98", "DT"] if ft != priority_fuel]

        for fuel_type in fuel_order:
            while current_used + used_now < max_sections:
                free = station.max_fuel[fuel_type] - station.fuel[fuel_type]
                if free < SECTION_CAPACITY:
                    break
                station.fuel[fuel_type] += SECTION_CAPACITY

                delivered_info.append(f"АЗС #{station.station_id}: {fuel_type} — {SECTION_CAPACITY} л")

                used_now += 1

        return used_now