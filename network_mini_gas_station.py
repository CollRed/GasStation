import simpy
import math
from core.mini_gas_station import MiniGasStation
from core.mini_dispatcher import generate_light_clients, generate_truck_clients
from core.tanker_mini_dispatcher import SharedTankerManager
from utils.logger import log


def run_simulation(sim_time=24, num_stations=16):
    log(f"Старт симуляции {num_stations} ААЗС")

    env = simpy.Environment()
    stations = []
    dispatcher = SharedTankerManager(env, stations, interval=24)

    for i in range(num_stations):
        station = MiniGasStation(env, station_id=i + 1, shared_dispatcher=dispatcher)
        stations.append(station)
        env.process(generate_light_clients(env, station))
        env.process(generate_truck_clients(env, station))

    env.run(until=sim_time)
    log("Симуляция завершена")

    total_clients = sum(s.serviced_clients for s in stations)
    total_profit = sum(s.profit for s in stations)

    log(f"Всего обслужено клиентов: {total_clients}")
    log(f"Общая прибыль: {total_profit:.2f} руб.")

    for station in stations:
        log(f"АЗС #{station.station_id} — клиентов: {station.serviced_clients}, прибыль: {station.profit:.2f} руб.")


    dispatcher = stations[0].shared_dispatcher

    total_truck_trips = len(dispatcher.trips_log)
    double_section_trips = sum(1 for t in dispatcher.trips_log if t["used_sections"] == 2)
    single_section_trips = sum(1 for t in dispatcher.trips_log if t["used_sections"] == 1)
    total_sections = sum(t["used_sections"] for t in dispatcher.trips_log)
    total_liters = sum(t["total_liters"] for t in dispatcher.trips_log)
    avg_per_trip = total_liters / total_truck_trips if total_truck_trips > 0 else 0
    optimal_trucks = total_liters / (16 * 12000)

    print("-----СТАТИСТИКА ПОСТАВОК-----")
    print(f"Вызовов по критическому уровню: {dispatcher.calls_critical}")
    print(f"Вызовов по времени: {dispatcher.calls_scheduled}")
    print(f"Всего рейсов бензовоза: {total_truck_trips}")
    print(f"  * двойных (2 секции): {double_section_trips}")
    print(f"  * одиночных (1 секция): {single_section_trips}")
    print(f"Всего секций: {total_sections}")
    print(f"Общий доставленный объём: {total_liters:.1f} л")
    print(f"Средний объём за рейс: {avg_per_trip:.1f} л")
    print(f"Оценка потребности в бензовозах: {math.ceil(optimal_trucks)} шт.")


if __name__ == "__main__":
    run_simulation(sim_time=36, num_stations=16)
