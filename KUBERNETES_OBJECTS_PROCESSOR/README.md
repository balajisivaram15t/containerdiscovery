# Kubernetes Object Processor  
![alt text](image-4.png)

## Purpose  
This tool provides functionality to perform the following actions:  

##### 1. Check for Existing Input JSON Files:  
   - Verifies if the required `input_jsons` files for all Kubernetes objects listed in `configuration_parameters.csv` are available under the directory `CLUSTER_manual_input_dir`.
   - If not, it attempts to connect to the Kubernetes cluster using the configuration file located in the `./kube` directory. Upon successful connection, it fetches the JSON and YAML files for all Kubernetes objects into the `CLUSTER_<Cluster_name>` directory.    

##### 2. Extract Required Fields:  
   - Processes the core logic to extract specified fields from the Kubernetes objects.

##### 3. Generate Output CSV Files:  
   - Writes and saves the extracted data into structured CSV files.  

---

## Installation and Execution  

##### 1. Unzip the File  
- Extract the contents of the zip file `FULL-SETUP` to your desired directory.  

##### 2. Ensure Python is Installed  
- Verify that the latest versions of Python and Pip are installed in your environment.  
- Refer to the [official Python documentation](https://docs.python.org/3/using/unix.html#getting-and-installing-the-latest-version-of-python) and [Pip installation guide](https://pip.pypa.io/en/stable/installation/) for instructions.  

##### 3. Install Dependencies  
- Navigate to the unzipped `FULL-SETUP` folder and locate the `requirements.txt` file. The main libraries required for this program include `numpy` and `pandas`.
- Install all dependencies using the following command:  
  ```bash  
  pip install -r requirements.txt   

##### 4. Verify `kubectl` Configuration  
- Ensure that `kubectl` is installed and properly configured.  
- The kubeconfig file should be present in the following locations:
  For Linux: `$HOME/.kube/config` and for Windows: `%USERPROFILE%\.kube\config`
- Verify your cluster connection by running the following sample command:  
  ```bash
  kubectl get nodes

##### 5. Run the Program with Manually Placed Input JSONs  
- If you are not connected to the cluster and are manually copying input JSON files, place them under the folder `CLUSTER_manual_input_dir/input_jsons`.  
  Ensure that the folder structure resembles the example below:  
  
  ![Folder Structure](image.png)

- Navigate to the root directory containing the `main.py` script.  
- Execute the script using the following command:  
  ```bash  
  python main.py  

- Sample output expected like below. The following execution shows that since the cluster is not connected, it checks for the availability of input JSON files under `CLUSTER_manual_input_dir/input_jsons`. It displays which objects have been processed and which ones are missing from the directory and could not be processed.  

![alt text](image-1.png)

##### 6. Run the Program while connected with cluster
- When the cluster is connected, it automatically fetches the input JSON and YAML files and saves them in the folder `CLUSTER_<Cluster_name>`.
- Navigate to the root directory containing the `main.py` script.  
- Execute the script using the following command:  
  ```bash  
  python main.py  
- Sample output expected like below. The following execution shows that the cluster is connected successfully and displays the objects that will be processed.

![alt text](image-2.png)

**Note:**  
- Ensure the `configuration_parameters.csv` file and naming convention of any files are not modified to avoid errors.  
- The output files are saved in the directory 'output_csv'. 


