from multiprocessing import Pool
from lab import run, json


def evaluate(pool, case, adaptive):
    rows = pool.starmap(run, [(case, seed, adaptive) for seed in range(52000,52100)])
    stats = {key:sum(row[key] for row in rows) for key in ['ok','held']}
    if case=='crossing':
        stats['zone_entries'] = sum(row['collision'] for row in rows)
        stats['pause_and_pass'] = sum(row['ok'] and row['stopped'] and row['resumed'] for row in rows)
    return stats


if __name__=='__main__':
    with Pool(4) as pool:
        print(json.dumps({case:{label:evaluate(pool,case,active)
                               for label,active in [('baseline',False),('adaptive',True)]}
                          for case in ('crossing','terrain','push')},indent=2))
