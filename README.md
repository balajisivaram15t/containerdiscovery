# Container Inventory 

This is an utility to extract, transform and visualize configuration information from kubernetes clusters for container-based workloads. 

## Features and Benefits:
- Connects to source Kubernetes clusters and extracts configuration information
- Transforms the extracted information into reusable format
- Dashboards and Visualization on the data for faster assessment and reporting
- Connects to any Kubernetes cluster via API endpoint and credentials.
- Assists teams in understanding source Kubernetes application configurations.
- Offers a comprehensive overview of cluster resources.
- Simplifies the interpretation of complex Kubernetes cluster configurations.
- Extracted data can be used to create templates for new clusters with similar or modified settings.
- Information available in JSON, YAML, or CSV formats for further analysis or configurations.

## Techincal Prerequisites:

- Python Environment (Python installed + libraries)
- Access to Kubernetes Clusters with Read Permissions
- PowerBI Desktop for report visualization

## Workflow:

The following diagram describes the steps involved in the workflow of using this utility: 
![Workflow Diagram](Workflow.png)


### Step 1

In this step a connection to cluster using Cluster’s kubeconfig is established and python scripts are run to extract the configuration information to json/yaml format. Detailed steps can be found here: 


https://dev.azure.com/ContainerMigrations/ContainerInventory/_git/ContainerInventory?path=/DISCOVER_KUBERNETES_INPUT_JSONS/README.md&_a=preview

### Step 2 

In this step, the extracted json files are parsed and specific information for pods, nodes, services, deployments, etc are extracted to custom CSV data sets. Detailed steps can be found here:  

https://dev.azure.com/ContainerMigrations/ContainerInventory/_git/ContainerInventory?path=/KUBERNETES_OBJECTS_PROCESSOR/README.md&_a=preview

### Step 3
In this step, preconfigured PowerBi Dashboards are applied on top of this dataset to give a visual representation of the configurations. 

Follow the below steps to setup PowerBI:

1. Make sure that you have all the exported CSV files under the dierctory C:\ContainerInventory
1. Select 'Transform Data' from the ribbon above.
2. Select the Query 'SourcePath' and select the first step named 'current_folder_path'.
3. Update the value of current_folder_path to the folder path where the code and PowerBI report is placed.
4. (Optional) In case there are any Queries with a warning sign, select the query and allow it to reload until the warning sign is cleared and data is generated.
5. From the ribbon above, select 'Close and Apply'

The refresh will be triggred automatically after a 'Close & Apply'. For reflecting any new changes, click on the Refresh Button on the ribbon.


## Folders

Available working folders: [DISCOVER_KUBERNETES_INPUT_JSONS](DISCOVER_KUBERNETES_INPUT_JSONS), [KUBERNETES_OBJECTS_PROCESSOR](KUBERNETES_OBJECTS_PROCESSOR), and [ZIP_FILES_INSTALLATION](ZIP_FILES_INSTALLATION).

The folders [DISCOVER_KUBERNETES_INPUT_JSONS](DISCOVER_KUBERNETES_INPUT_JSONS) and [KUBERNETES_OBJECTS_PROCESSOR](KUBERNETES_OBJECTS_PROCESSOR) are currently used for development work. However, to test or use the logic, please refer to the zipped folders under [ZIP_FILES_INSTALLATION](ZIP_FILES_INSTALLATION).
