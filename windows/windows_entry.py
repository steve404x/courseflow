# SPDX-License-Identifier: MIT OR GPL-3.0-only
"""Windows-only process entry point; native Python/GTK app code is unchanged."""
import os, sys, runpy, traceback, ctypes
from pathlib import Path
root=Path(os.environ['COURSEFLOW_INSTALL_ROOT'])
log=root/'courseflow.log'
with log.open('w',encoding='utf-8',buffering=1) as output:
    sys.stdout=sys.stderr=output
    sys.path.insert(0,str(root/'app'))
    try:
        runpy.run_path(str(root/'app'/'courseflow.py'),run_name='__main__')
    except SystemExit:
        raise
    except BaseException:
        traceback.print_exc()
        ctypes.windll.user32.MessageBoxW(None,f'CourseFlow could not start. See the diagnostic log:\n{log}', 'CourseFlow by Avanish',0x10)
        raise
