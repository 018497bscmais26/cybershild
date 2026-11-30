import json
from pathlib import Path
import platform
import sys
import tempfile
import time
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from backend.service import Service
from backend.data import events

def run():
    results=[]
    for count,device_count in [(500,50),(10000,500),(100000,500)]:
        with tempfile.TemporaryDirectory() as directory:
            service=Service(Path(directory)/'benchmark.sqlite')
            service.setup('benchmark','FictionalBenchmark!2026')
            token=service.login('benchmark','FictionalBenchmark!2026')
            service.seed(token,device_count)
            report=service.import_events(token,events(count,device_count))
            before=time.perf_counter()
            service.overview(token)
            query=time.perf_counter()-before
            results.append(dict(events=count,devices=device_count,import_result=report,dashboard_query_seconds=query,database_bytes=service.path.stat().st_size))
            print(json.dumps(results[-1]),flush=True)
            service.close()
    return dict(platform=platform.platform(),python=platform.python_version(),measurements=results,limitations='Wall-clock application timings on this host. GPU, CPU, RAM telemetry and interactive dashboard latency are not measured.')

if __name__=='__main__':
    result=run()
    Path('docs/PERFORMANCE_RESULTS.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
