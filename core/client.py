
class Client:
    _id_counter = 1

    def __init__(self, env, fuel_type, volume, service_time, station):
        self.env = env
        self.fuel_type = fuel_type
        self.volume = volume
        self.service_time = service_time
        self.homeStation = station

        self.id = Client._id_counter
        Client._id_counter += 1

    def __repr__(self):
        return f"[Клиент {self.id}: {self.fuel_type}, {self.volume:.1f} л]"
