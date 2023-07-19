import os
import sys
from ctk_cli import CLIArgumentParser


def main(args):  
    cwd = os.getcwd()
    print(cwd)
    os.chdir(cwd)

    cmd = "python3 ../ptc_code/generate_output_unet_cmd.py --patchsize {} --batchsize {} --basedir {} --resize {} --model {} --girderApiUrl {} \
                --girderToken {} --input_files {}".format(args.patch_size, args.batch_size, args.base_dir, args.resize, args.model, 
                                                          args.girderApiUrl, args.girderToken, args.input_files)
    print(cmd)
    sys.stdout.flush()
    os.system(cmd)  


if __name__ == "__main__":
    main(CLIArgumentParser().parse_args())