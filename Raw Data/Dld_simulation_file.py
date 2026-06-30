# ===============================
# AUTHOR : Elizabeth Chen
# CREATE DATE : June 25, 2024
# MODIFICATION DATE : August 7, 2024
# PURPOSE : Wrapper for DLD simulation files the improve interpretability for humans and for computer.
# SPECIAL NOTES : 
# ===============================


from pathlib import Path
import re
import pandas as pd
import matplotlib.pyplot as plt
import os

class Dld_Simulation_File:
    """
    Wrapper for DLD simulation files. Assumes the DLD simulation filenames follow one of the following formats:
        1)  N_(period number)_g_(gap distance)_particle_(particle size/diameter)_(path type).csv
        2)  N_(period number)_particle_(particle size/diameter)_(path type).csv
        3)  N_(period number)_particle_(particle size/diameter).csv
    If a filename does not follow one of these formats, it cannot be guaranteed that it will be properly interpretted
    """

    def __init__(self, filepath):
        self.filepath = Path(filepath)
        self.filename = self.filepath.parts[-1][:-4]
        filename = self.filepath.parts[-1]

        # Allow for files with varying amounts of metadata, filenames assumed to follow format
        
        # File has been pre-processed; filename follows format and includes period number, gap distance, particle size (diameter), and path type
        # Ex. N_9_g_25_particle_3.5_bumped.csv
        if re.match(r'N_(.*?)_g_(.*?)_particle_(.*?)_(.*?).csv',filename):
            fname_template = r'N_(.*?)_g_(.*?)_particle_(.*?)_(.*?).csv'
            self.N = int(re.search(fname_template, filename).group(1))
            self.gap_dist = int(re.search(fname_template, filename).group(2))
            self.particle_size = float(re.search(fname_template, filename).group(3))
            self.path_type = re.search(fname_template, filename).group(4)

        # File has been pre-processed; filename follows format and includes period number, gap distance, particle size (diameter), and path type
        # Ex. N_9_particle_3.5_bumped.csv
        elif re.match(r'N_(.*?)_particle_(.*?)_(.*?).csv',filename):
            fname_template = r'N_(.*?)_particle_(.*?)_(.*?).csv'
            self.N = int(re.search(fname_template, filename).group(1))
            self.particle_size = float(re.search(fname_template, filename).group(2))
            self.path_type = re.search(fname_template, filename).group(3)
        
        # File has not been labeled, but filename follows proper format and includes period number and particle size (diameter)
        # Ex. N_9_particle_3.5.csv
        elif re.match(r'N_(.*?)_particle_(.*?).csv',filename):
            fname_template = r'N_(.*?)_particle_(.*?)_(.*?).csv'
            self.N = int(re.search(fname_template, filename).group(1))
            self.particle_size = float(re.search(fname_template, filename).group(2))
            self.path_type = ""

        # Filename does not follow proper format 
        else:
            print(f"Unable to properly read {filename}. Please check the filename to see if it follows proper format") 
            self.N = "-1"
            self.particle_size = "none"
            self.path_type = ""

        # skipping rows that include metadata and do not conform to the format the rest of the data follows
        data = pd.read_csv(filepath, skiprows=7)
        data = data.rename(columns={"% x":"x"})
        
        #for now dropping last row because some files have time = 0.400 appended to end for no clear reason
        self.data = data.drop(len(data)-1)



def manually_label_files(dld_files):
    """
    Help user manually label/catagorize DLD simulation files based on path type: zigzag, bumped, or unknown
    Will rename the file to reflect the identified path type following the format: (filename with metadata)_(path type).csv

    How to use:
        The function will plot a given file's x and y coordinates. To label the currently graphed file:
            For zigzag: type "z" and enter
            For bumped: type "b" and enter
            For zigzag: just type enter
        The files will be automatically renamed
                 
    :param dld_files: List of Dld_Simulation_File instances, all instances must have filename and data defined
    """
    for file in dld_files:
        plt.title(f"N:{file.N}, particle_size{file.particle_size}")
        plt.plot(file.data.x, file.data.y)
        plt.show()

        val = input("Enter type of path:")
        label = "unknown"
        if (val == "z"):
            label = "zigzag"
        elif (val == "b"):
            label = "bumped"
            
        os.rename(file.filepath, f"{os.path.dirname(dld_files[0].filepath)}/{file.filename}_{label}.csv")
        
        print(file)