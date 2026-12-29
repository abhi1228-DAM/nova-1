from pathlib import Path as P
import json
def read(s):return P(s).read_text()
classic=read('original.html').replace('risk:68','risk:98').replace("||'Abhilash'","||'Operator'")
html=read('ui').replace('/*THREE*/','/*'+read('package/LICENSE')+'*/\n'+read('package/build/three.min.js'))+read('render')+read('core')+read('replay')+read('bench')+'\nconst ORIGINAL='+json.dumps(classic).replace('<','\\u003c')+';\n</script></html>'
P('NOVA-1-v1.12.html').write_text(read('cell.html')+'<script>/*'+read('package/LICENSE')+'*/\n'+read('package/build/three.min.js')+'</script><script>\n'+read('robot.js')+read('brain.js')+'\nconst ORIGINAL='+json.dumps(html).replace('<','\\u003c')+';\n</script></html>')
