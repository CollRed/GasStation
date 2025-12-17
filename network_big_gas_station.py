import simpy
import math
from core.big_gas_station import BigGasStation
from core.tanker_big_dispatcher import SharedTankerBigManager
from core.dispatcher import generate_light_clients, generate_truck_clients
from utils.logger import log


def run_simulation(sim_time=48, num_stations=1):
    log(f"Старт симуляции {num_stations} АЗС")

    env = simpy.Environment()
    stations = []
    dispatcher = SharedTankerBigManager(env, stations, interval=8)

    for i in range(num_stations):
        station = BigGasStation(env, station_id=i + 1, shared_dispatcher=dispatcher)
        stations.append(station)
        env.process(generate_light_clients(env, station))
        env.process(generate_truck_clients(env, station))

    env.run(until=sim_time)
    log("-----Симуляция завершена-----")


    total_clients = sum(s.serviced_clients for s in stations)
    total_profit = sum(s.profit for s in stations)

    log(f"Всего обслужено клиентов: {total_clients}")
    log(f"Общая прибыль: {total_profit:.2f} руб.")

    for station in stations:
        log(f"АЗС #{station.station_id} — клиентов: {station.serviced_clients}, прибыль: {station.profit:.2f} руб.")


    total_truck_trips = len(dispatcher.trips_log)
    total_sections = sum(t["used_sections"] for t in dispatcher.trips_log)
    total_liters = sum(t["total_liters"] for t in dispatcher.trips_log)
    avg_per_trip = total_liters / total_truck_trips if total_truck_trips > 0 else 0
    optimal_trucks = total_liters / (16 * 24000)


    count_2_sec = sum(1 for t in dispatcher.trips_log if t["tanker_capacity"] == 2)
    count_3_sec = sum(1 for t in dispatcher.trips_log if t["tanker_capacity"] == 3)
    count_4_sec = sum(1 for t in dispatcher.trips_log if t["tanker_capacity"] == 4)


    scheduled_deliveries = sum(1 for t in dispatcher.trips_log if t.get("is_scheduled"))

    print("-----СТАТИСТИКА ПОСТАВОК-----")
    print(f"Вызовов по критическому уровню: {dispatcher.calls_critical}")
    print(f"Вызовов по времени: {scheduled_deliveries}")
    print(f"Всего рейсов бензовоза: {total_truck_trips}")
    print(f"  * 2-секционных: {count_2_sec}")
    print(f"  * 3-секционных: {count_3_sec}")
    print(f"  * 4-секционных: {count_4_sec}")
    print(f"Всего секций: {total_sections}")
    print(f"Общий доставленный объём: {total_liters:.1f} л")
    print(f"Средний объём за рейс: {avg_per_trip:.1f} л")
    print(f"Оценка потребности в бензовозах: {math.ceil(optimal_trucks)} шт.")


if __name__ == "__main__":
    run_simulation(sim_time=36, num_stations=13)
