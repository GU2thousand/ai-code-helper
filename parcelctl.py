#!/usr/bin/env python3
"""Small interactive console for warehouse dispatch."""

from typing import Literal


PARCELS: dict[str, Literal['PACKING', 'READY']] = {
    'P-01': 'READY',
    'P-02': 'PACKING',
    'P-03': 'READY',
    'P-10': 'PACKING',
}


def main():
    print('Dispatch console')
    while True:
        try:
            parts = input('dispatch> ').split()
        except EOFError:
            return
        if not parts:
            continue
        if parts == ['quit']:
            print('bye')
            return
        if parts == ['list']:
            print(' '.join(sorted(PARCELS)))
        elif parts[0] == 'status':
            if len(parts) != 2:
                print('ERR usage: status <parcel-id>')
                continue
            parcel_id = parts[1]
            status = PARCELS.get(parcel_id)
            if status is None:
                print(f'ERR unknown parcel {parcel_id}')
            else:
                print(f'{parcel_id} {status}')
        else:
            print('ERR unknown command')


if __name__ == '__main__':
    main()
