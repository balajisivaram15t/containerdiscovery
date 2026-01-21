# Discover Kubernetes Objects JSONs  

![flow diagram](images/image-2.png)

## Purpose  
This script connects to a Kubernetes cluster, extracts object data as JSON files, and saves them in the `input_jsons` directory.

**Note:**  
- The program will automatically create the `input_jsons` folder if it does not already exist.

---

## Installation and Execution  

##### 1. Extract the Files  
- Unzip the file `FETCH_INPUT_JSONS_ONLY.zip` to your desired directory.  

##### 2. Ensure Python is Installed  
- Confirm that the latest version of Python is installed in your environment.  
- Refer to the [official Python documentation](https://docs.python.org/3/using/unix.html#getting-and-installing-the-latest-version-of-python) for installation instructions.

##### 3. Verify `kubectl` Configuration  
- Ensure that `kubectl` is installed and properly configured.  
- The kubeconfig file should be present in the following locations:
  For Linux: `$HOME/.kube/config` and for Windows: `%USERPROFILE%\.kube\config`
- Verify your cluster connection by running the following sample command:  
  ```bash
  kubectl get nodes

##### 4. Run the Program  
- Navigate to the directory containing the `main.py` script.  
- Execute the script using the following command:  
  ```bash  
  python main.py  
- When the connection is successful, the output will display the details of the contexts available in the kube config. Please enter the contetext/server you want to connect to. 
![alt text](images/Cluster-Context.png)

- After the cluster/context is chosen, the output will show the details of the different namespaces available and will prompt you to provide the namespaces details. 
![alt text](images/Namespaces.png)

- Once the namespace details are provided, the script will collect all the configuration information from the provided namespaces and will store it in the CLUSTER_<CLUSTER_NAME> folder. 
![alt text](images/Output.png)