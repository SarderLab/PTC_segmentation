# # Andrew Janowczyk

import argparse
import os
import girder_client
import glob
import numpy as np
import cv2
import torch
import sklearn.feature_extraction.image
import tiffslide as openslide
import json
from histomicstk.ptc_code.unet import UNet
from skimage.color import rgb2hsv
from skimage.filters import gaussian
from tqdm import tqdm
from scipy.ndimage.morphology import binary_fill_holes
import lxml.etree as ET
from xml_to_json import convert_xml_json

NAMES = ['ptc']
#-----helper function to split data into batches
def divide_batch(l, n):
    for i in range(0, l.shape[0], n):
        yield l[i:i + n,::]

def coordinate_pairs(v1,v2):
    for i in v1:
        for j in v2:
            yield i,j

def xml_suey(wsiMask, outputfile, fname, classNum, downsample,glob_offset):
    # make xml
    Annotations = xml_create()
    # add annotation
    for i in range(classNum)[1:]: # exclude background class
        Annotations = xml_add_annotation(Annotations=Annotations, annotationID=i)


    for value in np.unique(wsiMask)[1:]:
        # print output
        print('\t working on: annotationID ' + str(value))
        # get only 1 class binary mask
        binary_mask = np.zeros(np.shape(wsiMask)).astype('uint8')
        binary_mask[wsiMask == value] = 1

        # add mask to xml
        pointsList = get_contour_points(binary_mask, downsample=downsample,value=value,offset={'X':glob_offset[0],'Y':glob_offset[1]})
        for i in range(np.shape(pointsList)[0]):
            pointList = pointsList[i]
            Annotations = xml_add_region(Annotations=Annotations, pointList=pointList, annotationID=value)

    # save xml
    # print(dirs['xml_save_dir']+'/'+dirs['fileID']+'.xml')
    xml_save(Annotations=Annotations, filename=outputfile)
    #tmp = fname
    tmp = os.path.dirname(tmp)
    print(tmp)
    file_name = fname.split('/')[-1]
    gc = girder_client.GirderClient(apiUrl=args.girderApiUrl)
    gc.setToken(args.girderToken)
    item_dict = dict()
    for file in files:
        d = {file['name']:file['_id']}
        item_dict.update(d)
    print(item_dict)
    print(item_dict[file_name])
    annots = convert_xml_json(Annotations, NAMES)
    for annot in annots:
        _ = gc.post(path='annotation',parameters={'itemId':item_dict[file_name]}, data = json.dumps(annot))
        print('uploating layers')
    print('annotation uploaded...\n')

def get_contour_points(mask, downsample,value, offset={'X': 0,'Y': 0}):
    # returns a dict pointList with point 'X' and 'Y' values
    # input greyscale binary image
    maskPoints, contours = cv2.findContours(np.array(mask), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_TC89_KCOS)
    pointsList = []
    #maskPoints2=copy.deepcopy(maskPoints)

    for j in np.array(range(np.shape(maskPoints)[0])):
        if len(maskPoints[j])>2:
            #m=np.squeeze(np.asarray(maskPoints2[j]))
            #xMax=np.max(m[:,1])
            #xMin=np.min(m[:,1])
            #yMax=np.max(m[:,0])
            #yMin=np.min(m[:,0])
            #for point in maskPoints2[j]:
            #    point[0][0]-=yMin
            #    point[0][1]-=xMin

            #mask=np.zeros((xMax-xMin,yMax-yMin))

            #mask=cv2.fillConvexPoly(img=mask,points=maskPoints2[j],color=1)

            if cv2.contourArea(maskPoints[j]) > 2:#args.min_size[value-1]:
                pointList = []
                for i in np.array(range(0,np.shape(maskPoints[j])[0],4)):
                    point = {'X': (maskPoints[j][i][0][0] * downsample) + offset['X'], 'Y': (maskPoints[j][i][0][1] * downsample) + offset['Y']}
                    pointList.append(point)
                pointsList.append(pointList)
    return np.array(pointsList)

### functions for building an xml tree of annotations ###
def xml_create(): # create new xml tree
    # create new xml Tree - Annotations
    Annotations = ET.Element('Annotations')
    return Annotations

def xml_add_annotation(Annotations, annotationID=None): # add new annotation
    # add new Annotation to Annotations
    # defualts to new annotationID
    if annotationID == None: # not specified
        annotationID = len(Annotations.findall('Annotation')) + 1
    if annotationID in [1,2]:
        Annotation = ET.SubElement(Annotations, 'Annotation', attrib={'Type': '4', 'Visible': '0', 'ReadOnly': '0', 'Incremental': '0', 'LineColorReadOnly': '0', 'LineColor': str(xml_color[annotationID-1]), 'Id': str(annotationID), 'NameReadOnly': '0'})
    else:
        Annotation = ET.SubElement(Annotations, 'Annotation', attrib={'Type': '4', 'Visible': '1', 'ReadOnly': '0', 'Incremental': '0', 'LineColorReadOnly': '0', 'LineColor': str(xml_color[annotationID-1]), 'Id': str(annotationID), 'NameReadOnly': '0'})
    Regions = ET.SubElement(Annotation, 'Regions')
    return Annotations

def xml_add_region(Annotations, pointList, annotationID=-1, regionID=None): # add new region to annotation
    # add new Region to Annotation
    # defualts to last annotationID and new regionID
    Annotation = Annotations.find("Annotation[@Id='" + str(annotationID) + "']")
    Regions = Annotation.find('Regions')
    if regionID == None: # not specified
        regionID = len(Regions.findall('Region')) + 1
    Region = ET.SubElement(Regions, 'Region', attrib={'NegativeROA': '0', 'ImageFocus': '-1', 'DisplayId': '1', 'InputRegionId': '0', 'Analyze': '0', 'Type': '0', 'Id': str(regionID)})
    Vertices = ET.SubElement(Region, 'Vertices')
    for point in pointList: # add new Vertex
        ET.SubElement(Vertices, 'Vertex', attrib={'X': str(point['X']), 'Y': str(point['Y']), 'Z': '0'})
    # add connecting point
    ET.SubElement(Vertices, 'Vertex', attrib={'X': str(pointList[0]['X']), 'Y': str(pointList[0]['Y']), 'Z': '0'})
    return Annotations

def xml_save(Annotations, filename):
    xml_data = ET.tostring(Annotations, pretty_print=True)
    #xml_data = Annotations.toprettyxml()
    f = open(filename, 'wb')
    f.write(xml_data)
    f.close()

def read_xml(filename):
    # import xml file
    tree = ET.parse(filename)
    root = tree.getroot()



# ----- parse command line arguments
parser = argparse.ArgumentParser(description='Make output for entire image using Unet')
parser.add_argument('input_pattern',
                    help="input filename pattern. try: *.png, or tsv file containing list of files to analyze",
                    nargs="*")

parser.add_argument('-p', '--patchsize', help="patchsize, default 256", default=256, type=int)
parser.add_argument('-s', '--batchsize', help="batchsize for controlling GPU memory usage, default 10", default=10, type=int)
parser.add_argument('-o', '--outdir', help="outputdir, default ./output/", default="./output/", type=str)
parser.add_argument('-r', '--resize', help="resize factor 1=1x, 2=2x, .5 = .5x", default=1, type=float)
parser.add_argument('-m', '--model', help="model", default="best_model.pth", type=str)
parser.add_argument('-i', '--gpuid', help="id of gpu to use", default=0, type=int)
parser.add_argument('-f', '--force', help="force regeneration of output even if it exists", default=False,
                    action="store_true")
parser.add_argument('-b', '--basepath',
                    help="base path to add to file names, helps when producing data using tsv file as input",
                    default="", type=str)
parser.add_argument('-u','--girderApiUrl',help="girder api url",default="",type=str)
parser.add_argument('-t','--girderToken',help="girder Token",default ="",type=str)

args = parser.parse_args()

if not (args.input_pattern):
    parser.error('No images selected with input pattern')

OUTPUT_DIR = args.outdir
resize = args.resize

batch_size = args.batchsize
patch_size = args.patchsize
stride_size = patch_size//2
xml_color = [65280, 16776960,65535, 255, 16711680, 33023]


# ----- load network
device = torch.device(args.gpuid if torch.cuda.is_available() else 'cpu')

checkpoint = torch.load(args.model, map_location=lambda storage, loc: storage) #load checkpoint to CPU and then put to device https://discuss.pytorch.org/t/saving-and-loading-torch-models-on-2-machines-with-different-number-of-gpu-devices/6666
model = UNet(n_classes=checkpoint["n_classes"], in_channels=checkpoint["in_channels"],
             padding=checkpoint["padding"], depth=checkpoint["depth"], wf=checkpoint["wf"],
             up_mode=checkpoint["up_mode"], batch_norm=checkpoint["batch_norm"]).to(device)
model.load_state_dict(checkpoint["model_dict"])
model.eval()

print(f"total params: \t{sum([np.prod(p.size()) for p in model.parameters()])}")

# ----- get file list

if not os.path.exists(OUTPUT_DIR):
    os.makedirs(OUTPUT_DIR)

files = []
#basepath = args.basepath  #
#basepath = basepath + os.sep if len(
#    basepath) > 0 else ""  # if the user supplied a different basepath, make sure it ends with an os.sep

#if len(args.input_pattern) > 1:  # bash has sent us a list of files
files = args.input_pattern
#elif args.input_pattern[0].endswith("tsv"):  # user sent us an input file
    # load first column here and store into files
    #with open(args.input_pattern[0], 'r') as f:
#         for line in f:
#             if line[0] == "#":
#                 continue
#             files.append(basepath + line.strip().split("\t")[0])
# else:  # user sent us a wildcard, need to use glob to find files
#     files = glob.glob(args.basepath + args.input_pattern[0])


# ------ work on files
for fname in files:

    fname = fname.strip()
    newfname_class = "%s%s_ptc.xml" % (OUTPUT_DIR, os.path.basename(fname)[0:-4])

    print(f"working on file: \t {fname}")
    print(f"saving to : \t {newfname_class}")

    if not args.force and os.path.exists(newfname_class):
        print("Skipping as output file exists")
        continue

    # cv2.imwrite(newfname_class, np.zeros(shape=(1, 1)))
    slide=openslide.OpenSlide(fname)
    dim_x,dim_y=slide.dimensions
    offsetx=0
    offsety=0
    step=stride_size
    wsiMask = np.zeros([dim_y, dim_x]).astype(np.uint8)

    index_y=np.array(range(offsety,dim_y+offsety,step))
    index_x=np.array(range(offsetx,dim_x+offsetx,step))

    resRatio=8

    fullSize=slide.level_dimensions[0]
    ds_1=fullSize[0]/resRatio
    ds_2=fullSize[1]/resRatio
    thumbIm=np.array(slide.get_thumbnail((ds_1,ds_2)))

    hsv=rgb2hsv(thumbIm)
    g=gaussian(hsv[:,:,1],5)
    binary=(g>0.05).astype('bool')
    binary=binary_fill_holes(binary)
    totalpatches=len(index_x)*len(index_y)


    with tqdm(total=totalpatches,unit='image',colour='green',desc='Total WSI progress') as pbar:
        for i,j in coordinate_pairs(index_y,index_x):
            yEnd = min(dim_y+offsety,i+patch_size)
            xEnd = min(dim_x+offsetx,j+patch_size)
            # yStart_small = int(np.round((i-offsety)/resRatio))
            # yStop_small = int(np.round(((i-offsety)+args.boxSize)/resRatio))
            # xStart_small = int(np.round((j-offsetx)/resRatio))
            # xStop_small = int(np.round(((j-offsetx)+args.boxSize)/resRatio))
            yStart_small = int(np.round((i-offsety)/resRatio))
            yStop_small = int(np.round(((yEnd-offsety))/resRatio))
            xStart_small = int(np.round((j-offsetx)/resRatio))
            xStop_small = int(np.round(((xEnd-offsetx))/resRatio))
            box_total=(xStop_small-xStart_small)*(yStop_small-yStart_small)
            pbar.update(1)
            if np.sum(binary[yStart_small:yStop_small,xStart_small:xStop_small])>(0.01*box_total):

                xLen=xEnd-j
                yLen=yEnd-i

                dxS=j
                dyS=i
                dxE=j+xLen
                dyE=i+yLen



                im=np.array(slide.read_region((dxS,dyS),0,(xLen,yLen)))[:,:,:3]


                if xLen < patch_size:
                    xpad = patch_size-xLen
                else:
                    xpad=0

                if yLen < patch_size:
                    ypad = patch_size-yLen
                else:
                    ypad=0

                im = np.pad(im,[(0,ypad),(0,xpad),(0,0)],mode="reflect")
                im = np.pad(im, [(stride_size//2, stride_size//2), (stride_size//2, stride_size//2), (0, 0)], mode="reflect")
                im=np.expand_dims(im,0)

                # print(im.shape)
                # print(xpad)
                # print(ypad)

                arr_out_gpu = torch.from_numpy(im.transpose(0, 3, 1, 2) / 255).type('torch.FloatTensor').to(device)
                output_batch = model(arr_out_gpu)
                output_batch = output_batch.detach().cpu().numpy()
                output = output_batch.transpose((0, 2, 3, 1))

                # print(output.shape)
                # if dxE != dim_x:
                #     output[:,:,-stride_size//2:]=0
                # if dyE != dim_y:
                #     output[:,-stride_size//2:,:]=0

                # if dxS != offsetx:
                #     output[:,:,:stride_size//2]=0
                # if dyS != offsety:
                #     output[:,:stride_size//2,:]=0



                output=output[:,stride_size//2:-stride_size//2,stride_size//2:-stride_size//2,:]
                output=output[:,0:yLen,0:xLen,:]
                output=np.squeeze(np.argmax(output,axis=-1))
                # print(output.shape)

                # try:

                wsiMask[dyS:dyE,dxS:dxE]=np.maximum(output,
                    wsiMask[dyS:dyE,dxS:dxE])
                # except:


    xml_suey(wsiMask, newfname_class, fname,classNum=2, downsample=1,glob_offset=[0,0])
    print('made it!')
    slide.close()
    del wsiMask
    # exit()

    # # io = cv2.cvtColor(cv2.imread(fname),cv2.COLOR_BGR2RGB)
    # # io = cv2.resize(io, (0, 0), fx=args.resize, fy=args.resize)
    #
    # io_shape_orig = np.array(io.shape)
    #
    # #add half the stride as padding around the image, so that we can crop it away later
    # io = np.pad(io, [(stride_size//2, stride_size//2), (stride_size//2, stride_size//2), (0, 0)], mode="reflect")
    #
    # io_shape_wpad = np.array(io.shape)
    #
    # #pad to match an exact multiple of unet patch size, otherwise last row/column are lost
    # npad0 = int(np.ceil(io_shape_wpad[0] / patch_size) * patch_size - io_shape_wpad[0])
    # npad1 = int(np.ceil(io_shape_wpad[1] / patch_size) * patch_size - io_shape_wpad[1])
    #
    # io = np.pad(io, [(0, npad0), (0, npad1), (0, 0)], mode="constant")
    #
    # arr_out = sklearn.feature_extraction.image.extract_patches(io,(patch_size,patch_size,3),stride_size)
    # arr_out_shape = arr_out.shape
    # arr_out = arr_out.reshape(-1,patch_size,patch_size,3)
    #
    # #in case we have a large network, lets cut the list of tiles into batches
    # output = np.zeros((0,checkpoint["n_classes"],patch_size,patch_size))
    # for batch_arr in divide_batch(arr_out,batch_size):
    #
    #     arr_out_gpu = torch.from_numpy(batch_arr.transpose(0, 3, 1, 2) / 255).type('torch.FloatTensor').to(device)
    #
    #     # ---- get results
    #     output_batch = model(arr_out_gpu)
    #
    #     # --- pull from GPU and append to rest of output
    #     output_batch = output_batch.detach().cpu().numpy()
    #
    #     output = np.append(output,output_batch,axis=0)
    #
    #
    # output = output.transpose((0, 2, 3, 1))
    #
    # #turn from a single list into a matrix of tiles
    # output = output.reshape(arr_out_shape[0],arr_out_shape[1],patch_size,patch_size,output.shape[3])
    #
    # #remove the padding from each tile, we only keep the center
    # output=output[:,:,stride_size//2:-stride_size//2,stride_size//2:-stride_size//2,:]
    #
    # #turn all the tiles into an image
    # output=np.concatenate(np.concatenate(output,1),1)
    #
    # #incase there was extra padding to get a multiple of patch size, remove that as well
    # output = output[0:io_shape_orig[0], 0:io_shape_orig[1], :] #remove paddind, crop back
    #
    # # --- save output
    #
    # # cv2.imwrite(newfname_class, (output.argmax(axis=2) * (256 / (output.shape[-1] - 1) - 1)).astype(np.uint8))
    # cv2.imwrite(newfname_class, output.argmax(axis=2) * (256 / (output.shape[-1] - 1) - 1))
