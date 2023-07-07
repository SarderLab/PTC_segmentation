import os
import sys
sys.path.append("..")

from ctk_cli import CLIArgumentParser

from histomicstk.ptc_code.unet import UNet



def main(args):  
    # cwd = os.getcwd()
    # print(cwd)
    # os.chdir(cwd)

    cmd = "python3 ../ptc_code/generate_output_unet_cmd.py --patchsize {} --batchsize {} --outdir {} --resize {} --model {} --force {} --girderApiUrl {} --girderToken {}".format(args.patch_size,args.batch_size,args.resize,args.outputDirectory,args.resize,args.model,args.force,args.girderApiUrl,args.girderToken)
    print(cmd)
    sys.stdout.flush()
    os.system(cmd)  

if __name__ == "__main__":
    main(CLIArgumentParser().parse_args())