import argparse
import json
from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.data import events

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--events',type=int,default=500)
    p.add_argument('--devices',type=int,default=50)
    p.add_argument('--seed',type=int,default=42)
    p.add_argument('--output',type=Path,default=Path('datasets/events_500.json'))
    args=p.parse_args()
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(list(events(args.events,args.devices,args.seed)),indent=2),encoding='utf-8')
    print(args.output.resolve())
