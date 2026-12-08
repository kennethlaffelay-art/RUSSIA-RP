"""Reuse bounded native runner, isolate all NEW outputs to this next-research dir."""
import pathlib,sys
HERE=pathlib.Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
import run_native_fixture as runner
runner.ROOT=HERE
runner.PROJECT=HERE.parent.parent
if __name__=='__main__':runner.main()
