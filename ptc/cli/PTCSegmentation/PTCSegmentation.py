import os
import sys
import argparse


sys.path.append("..")



def main(args):  
    # cwd = os.getcwd()
    # print(cwd)
    # os.chdir(cwd)

    cmd = "python3 ../ptc_code/generate_output_unet_cmd.py --patchsize {} --batchsize {} --outdir {} --resize {} --model {} --force {} --girderApiUrl {} --girderToken {} --input_files {}".format(args.patch_size,args.batch_size,args.resize,args.outputDirectory,args.resize,args.model,args.force,args.girderApiUrl,args.girderToken,args.input_files)
    print(cmd)
    sys.stdout.flush()
    os.system(cmd)  

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument('-p','--patch_size')
    parser.add_argument('-b','--batch_size')
    parser.add_argument('-o','--outputDirectory')
    parser.add_argument('-r','--resize')
    parser.add_argument('-m','--model')
    parser.add_argument('-f','--force')
    parser.add_argument('--girderApiUrl')
    parser.add_argument('--girderToken')
    parser.add_argument('--input_files')
    main(parser.parse_args())