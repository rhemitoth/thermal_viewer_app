## ---------------------------
##
## Script name: Visualize Thermal Images
##
## Author: Rhemi Toth
##
## Date Created: 2024-07-01
##
## Email: rhemitoth@g.harvard.edu
##

## ---------------------------
##
## Notes: Script reads raw thermal tiffs, plots them in R, and saves the plots.
##
##
## ---------------------------`


# Import Packages ---------------------------------------------------------


library(tidyverse)
library(terra)


# Specify File Paths ------------------------------------------------------

input_directory <- '/Users/rhemitoth/Downloads/Have Rhemi check/' # Directory where the TIFFs are saved. Can use the directory of the SD card.

#input_direcrtory <- "/Users/rhemitoth/Desktop/Thermal Camera"
output_directory <- "/Users/rhemitoth/Documents/PhD/Cembra/R_Working/output/temp_plots/" # Directory where the colored pictures will be saved
tiff_list <- list.files(input_directory)
#tiff_list <- c("/Users/rhemitoth/Library/CloudStorage/GoogleDrive-rhemitoth@g.harvard.edu/Shared drives/2C2T_Cembra/Rhemi_Phd_data/FS 40 DATA collection/RAW DATA/week8_9/Thermocam/file-20240920-140026_burst2.tiff")
for(i in 1:length(tiff_list)){
  print(i)
  img_filename <- tiff_list[i]
  r <- rast(paste(input_directory,img_filename,sep = ""))
  tiff_df <- as.data.frame(r,xy =TRUE)
  names(tiff_df) <- c("x","y","radiance")
  p <- ggplot(tiff_df, aes(x=x,y=-y,fill=radiance))+
    geom_raster()+
    scale_fill_viridis_c(option="plasma")+
    ggtitle(img_filename)+
    theme_void()
  outpath <- paste(output_directory,img_filename,sep="")
  ggsave(filename = outpath,
         width =6,
         height = 4,
         units = "in",
         device = "tiff")
}


