import json
from evaluate import benchmark, policy, pd

if __name__ == '__main__':
    print(json.dumps({name:benchmark(fn, stress=True)
                      for name,fn in [('pd',pd),('ppo',policy())]},indent=2))
