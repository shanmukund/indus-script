import runpy,sys
sys.argv=['x',sys.argv[1]]
g=runpy.run_path('check.py')
