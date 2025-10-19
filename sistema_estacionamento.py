"""
Sistema simples de estacionamento (linha de comando)
Recursos:
- Registrar entrada de veículo (placa)
- Registrar saída e calcular tarifa com base no tempo estacionado
- Listar veículos estacionados
- Capacidade limitada
- Persistência simples em arquivo JSON (opcional)

Como usar:
- Rode: python sistema_estacionamento.py
- Siga o menu interativo.
"""

import json
from datetime import datetime, timedelta
import math
import os

DATA_FILE = 'parking_data.json'


def now():
    return datetime.now()


def serialize_dt(dt):
    return dt.isoformat()


def deserialize_dt(s):
    return datetime.fromisoformat(s)


class ParkingLot:
    def __init__(self, capacity=10, hourly_rate=5.0, initial_fee=2.0):
        self.capacity = capacity
        self.hourly_rate = hourly_rate
        self.initial_fee = initial_fee
        # parked: plate -> {"entry": iso8601 str}
        self.parked = {}
        # totals for reporting (not strictly necessary)
        self.total_collected = 0.0

    def load(self, path=DATA_FILE):
        if not os.path.exists(path):
            return
        with open(path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        self.capacity = data.get('capacity', self.capacity)
        self.hourly_rate = data.get('hourly_rate', self.hourly_rate)
        self.initial_fee = data.get('initial_fee', self.initial_fee)
        self.parked = {p: {'entry': v['entry']} for p, v in data.get('parked', {}).items()}
        self.total_collected = data.get('total_collected', 0.0)

    def save(self, path=DATA_FILE):
        data = {
            'capacity': self.capacity,
            'hourly_rate': self.hourly_rate,
            'initial_fee': self.initial_fee,
            'parked': self.parked,
            'total_collected': self.total_collected,
        }
        with open(path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

    def available_spots(self):
        return self.capacity - len(self.parked)

    def park_vehicle(self, plate: str):
        plate = plate.strip().upper()
        if plate in self.parked:
            return False, 'Veículo já está estacionado.'
        if self.available_spots() <= 0:
            return False, 'Estacionamento cheio.'
        self.parked[plate] = {'entry': serialize_dt(now())}
        return True, f'Entrada registrada para {plate} às {self.parked[plate]["entry"]}'

    def _calculate_fee(self, entry_dt: datetime, exit_dt: datetime) -> float:
        # calcula tempo em horas (arredonda pra cima)
        diff = exit_dt - entry_dt
        hours = diff.total_seconds() / 3600.0
        charged_hours = math.ceil(max(0.0, hours))
        # tarifa: initial_fee + hourly_rate * charged_hours
        fee = self.initial_fee + (self.hourly_rate * charged_hours)
        return round(fee, 2), charged_hours

    def remove_vehicle(self, plate: str):
        plate = plate.strip().upper()
        if plate not in self.parked:
            return False, 'Veículo não encontrado.'
        entry_str = self.parked[plate]['entry']
        entry_dt = deserialize_dt(entry_str)
        exit_dt = now()
        fee, hours = self._calculate_fee(entry_dt, exit_dt)
        # remove
        del self.parked[plate]
        self.total_collected += fee
        return True, {
            'plate': plate,
            'entry': entry_dt,
            'exit': exit_dt,
            'hours_charged': hours,
            'fee': fee
        }

    def list_parked(self):
        result = []
        for plate, info in sorted(self.parked.items()):
            entry = deserialize_dt(info['entry'])
            result.append({'plate': plate, 'entry': entry})
        return result


def clear_console():
    os.system('cls' if os.name == 'nt' else 'clear')


def main_menu(p: ParkingLot):
    while True:
        print('\n=== SISTEMA DE ESTACIONAMENTO ===')
        print(f'Capacidade: {p.capacity} | Vagas disponíveis: {p.available_spots()}')
        print(f'Tarifa inicial: R$ {p.initial_fee:.2f} | Por hora: R$ {p.hourly_rate:.2f}')
        print('\n1) Registrar entrada')
        print('2) Registrar saída')
        print('3) Listar veículos estacionados')
        print('4) Ajustar configurações (capacidade/tarifas)')
        print('5) Salvar e sair')
        print('0) Sair sem salvar')
        opt = input('\nEscolha uma opção: ').strip()

        if opt == '1':
            plate = input('Informe a placa (ex: ABC1D23): ').strip()
            ok, msg = p.park_vehicle(plate)
            print(msg)
        elif opt == '2':
            plate = input('Informe a placa: ').strip()
            ok, info = p.remove_vehicle(plate)
            if not ok:
                print(info)
            else:
                print('\nSaída registrada:')
                print(f"Placa: {info['plate']}")
                print(f"Entrada: {info['entry'].strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"Saída: {info['exit'].strftime('%Y-%m-%d %H:%M:%S')}")
                print(f"Horas cobradas: {info['hours_charged']}")
                print(f"Valor a pagar: R$ {info['fee']:.2f}")
        elif opt == '3':
            parked = p.list_parked()
            if not parked:
                print('Nenhum veículo estacionado.')
            else:
                print('\nVeículos estacionados:')
                for v in parked:
                    print(f"- {v['plate']} (entrada: {v['entry'].strftime('%Y-%m-%d %H:%M:%S')})")
        elif opt == '4':
            try:
                cap = int(input('Nova capacidade (enter = manter): ') or p.capacity)
                init = float(input('Nova tarifa inicial (enter = manter): ') or p.initial_fee)
                hr = float(input('Nova tarifa por hora (enter = manter): ') or p.hourly_rate)
            except ValueError:
                print('Entrada inválida. Valores não alterados.')
            else:
                p.capacity = cap
                p.initial_fee = init
                p.hourly_rate = hr
                print('Configurações atualizadas.')
        elif opt == '5':
            p.save()
            print('Dados salvos. Saindo...')
            break
        elif opt == '0':
            print('Saindo sem salvar.')
            break
        else:
            print('Opção inválida.')


if __name__ == '__main__':
    lot = ParkingLot(capacity=20, hourly_rate=4.5, initial_fee=2.5)
    # tente carregar dados anteriores
    lot.load()
    try:
        main_menu(lot)
    except KeyboardInterrupt:
        print('\nInterrompido pelo usuário. Salvando antes de sair...')
        lot.save()
        print('Salvo. Tchau!')
