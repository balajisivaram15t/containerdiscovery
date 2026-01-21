"""
This script processes Kubernetes objects by discovering and processing JSON files.
"""
import os
from platform import processor
from typing import List, Dict, Optional
from kubernetes_objects.common_handler import KubernetesHandler
from kubernetes_objects.pod_handler import PodHandler
from kubernetes_objects.service_handler import ServiceHandler
from kubernetes_objects.replicaset_handler import ReplicaSetHandler
from kubernetes_objects.hpa_handler import HPAHandler
from kubernetes_objects.pv_handler import PVHandler
from kubernetes_objects.pvc_handler import PVCHandler
from kubernetes_objects.ingress_handler import IngressHandler
from kubernetes_objects.podmetric_handler import PodUsageHandler

class KubernetesProcessor:
    def __init__(self, output_dir: str = 'output_csv', config_csv_path: str = 'configuration_parameters.csv') -> None:
        self.output_dir = output_dir  # Use the property directly
        self.config_csv_path = config_csv_path  # Use the property directly
        self.handler = KubernetesHandler()

        # Initialize child handlers
        self.pod_handler = PodHandler(self.handler)
        self.service_handler = ServiceHandler(self.handler)
        self.replicaset_handler = ReplicaSetHandler(self.handler)
        self.hpa_handler = HPAHandler(self.handler)
        self.pv_handler = PVHandler(self.handler)
        self.pvc_handler = PVCHandler(self.handler)
        self.ingress_handler = IngressHandler(self.handler)
        self.pod_usage_handler = PodUsageHandler(self.handler)

        # Map object types to their respective handler methods
        self.child_object_handlers: Dict[str, callable] = {
            'Service': self.service_handler.process_service_data,
            'ReplicaSet': self.replicaset_handler.process_replicaset_data,
            'Pod': self.pod_handler.process_pod_data,
            'HorizontalPodAutoscaler': self.hpa_handler.process_hpa_data,
            'PersistentVolume': self.pv_handler.process_pv_data,
            'PersistentVolumeClaim': self.pvc_handler.process_pvc_data,
            'Ingress': self.ingress_handler.process_ingress_data,
            'PodMetricsList': self.pod_usage_handler.process_pod_metric_data
        }

    @property
    def output_dir(self) -> str:
        """
        Get the output directory.

        Returns:
            str: The output directory path.
        """
        return self._output_dir

    @output_dir.setter
    def output_dir(self, value: str) -> None:
        """
        Set the output directory.

        Args:
            value (str): The new output directory path.
        """
        if not value:
            raise ValueError("Output directory cannot be empty.")
        os.makedirs(value, exist_ok=True)  # Ensure the directory exists
        self._output_dir = value

    @property
    def config_csv_path(self) -> str:
        """
        Get the configuration CSV file path.

        Returns:
            str: The configuration CSV file path.
        """
        return self._config_csv_path

    @config_csv_path.setter
    def config_csv_path(self, value: str) -> None:
        """
        Set the configuration CSV file path.

        Args:
            value (str): The new configuration CSV file path.
        """
        if not value:
            raise ValueError("Configuration CSV path cannot be empty.")
        if not os.path.isfile(value):
            raise FileNotFoundError(f"Configuration CSV file '{value}' does not exist.")
        self._config_csv_path = value

    def process_kubernetes_object(self, ns: str, object_type: str, json_file_path: str) -> None:
        """
        Process a Kubernetes object based on its type and JSON file path.

        Args:
            ns (str): The namespace of the object.
            object_type (str): The type of the Kubernetes object.
            json_file_path (str): The path to the JSON file containing the object data.
        """
        if not os.path.exists(json_file_path):
            print(f"JSON file {json_file_path} not found for {object_type}. Skipping.\n")
            return

        config_template = self.handler.load_config_param(self.config_csv_path)
        retrival_type = None
        kube_objects_data = self.handler.load_input_kube_object(json_file_path)

        for row in config_template:
            if object_type == row['Item']:
                retrival_type = row['Retrieval Type']
                break

        if retrival_type == 'Parent':
            extracted_data = self.handler.extract_parent_object_config(kube_objects_data, config_template, object_type)
            self.handler.save_objects_to_csv(ns, extracted_data, object_type, self.output_dir, config_template)
        elif retrival_type == 'Child':
            handler_function = self.child_object_handlers.get(object_type)
            if handler_function:
                extracted_data = handler_function(kube_objects_data, config_template)
                self.handler.save_objects_to_csv(ns, extracted_data, object_type, self.output_dir, config_template)
        else:
            print(f"No retrieval type found for {object_type} in the CSV template. Skipping.\n")

    def process_namespaces(self, namespaces: List[str], base_dir: str) -> None:
        """
        Process Kubernetes objects for the given namespaces.

        Args:
            namespaces (List[str]): List of namespaces to process.
            base_dir (str): The base directory for the cluster.
        """
        if not self.handler.processing_cluster_scoped_objects:
            for ns in namespaces:
                input_json_dir = f'json_manifests/{ns}_namespace'
                input_yaml_dir = f'yaml_manifests/{ns}_namespace'

                print(f"Processing objects for Namespace: {ns}")
                objects_to_process = self.handler.saved_json_files_kube_cluster(base_dir, ns, input_json_dir, self.config_csv_path,
                                                                   input_yaml_dir)

                if not objects_to_process:
                    print("No JSON files found for Kubernetes objects. Terminating the program.\n")
                    exit(1)

                for obj in objects_to_process:
                    if obj['type'] not in self.handler.CLUSTER_SCOPED_OBJECTS:
                        self.process_kubernetes_object(ns, obj['type'], obj['json_file'])

    def process_cluster_scoped_objects(self, cluster_dir: str, namespace: str = '') -> None:
        """
        Process cluster-scoped objects.

        Args:
            :param cluster_dir: The directory for the cluster.
            :param namespace: The namespace for the objects (default is empty) since its cluster scoped.
        """
        cs_objects_to_process = self.handler.check_if_cluster_objects_to_be_processed()
        if cs_objects_to_process:
            for cs_object in cs_objects_to_process:
                json_dir = f'json_manifests'
                yaml_dir = f'yaml_manifests'
                processor.handler.saved_json_files_kube_cluster(cluster_name_dir=cluster_dir,
                                                                                     namespace=namespace,
                                                                                     input_json_dir=json_dir,
                                                                                     csv_file=self.config_csv_path,
                                                                                     input_yaml_dir=yaml_dir)

                obj_json_file = os.path.join(f"{cluster_dir}/json_manifests/{cs_object}.json")
                if cs_object in self.handler.METRICS_SERVER_OBJECTS:
                    self.handler.convert_raw_json_to_utf8(obj_json_file)
                self.process_kubernetes_object(ns=namespace, object_type=cs_object, json_file_path=obj_json_file)

if __name__ == "__main__":
    processor = KubernetesProcessor()

    print("\nProgram started...\n")

    user_choice = processor.handler.get_connection_type()
    print(f"You selected: {user_choice}")

    if user_choice == '1':

        contexts = processor.handler.get_kubeconfig_contexts()
        if not contexts:
            print("No Kubernetes contexts found in kubeconfig.")
            exit(1)

        selected_context = processor.handler.select_kube_context(contexts)
        for context in selected_context:
            processor.handler.switch_context(context)

            if processor.handler.check_k8s_cluster_connection():  # Call the method from KubernetesHandler
                cluster_name = processor.handler.get_cluster_name_from_current_context()  # Call the method from KubernetesHandler
                cluster_name_dir = f"CLUSTER_{cluster_name}"
                print(f"Connected to the cluster named '{cluster_name}'.\n")

                namespace_entry = processor.handler.select_namespace()  # Call the method from KubernetesHandler

                if namespace_entry == '--all-namespaces':
                    print("Processing objects for all namespaces...")
                    namespaces = processor.handler.get_cluster_namespaces()  # Call the method from KubernetesHandler
                else:
                    namespaces = namespace_entry

                processor.process_namespaces(namespaces, cluster_name_dir)
                processor.process_cluster_scoped_objects(cluster_name_dir, namespace='')

            else:
                print("No connection to a Kubernetes cluster was found. Terminating the program.\n")
                exit(1)

    elif user_choice == '2':
        print("No connection to a Kubernetes cluster was found. Hence looking for manual placement of JSON files.\n")

        cluster_name_dir = processor.handler.cluster_directory_exists()
        namespaces = processor.handler.namespace_directory_exists(cluster_name_dir)

        processor.process_namespaces(namespaces, cluster_name_dir)
        processor.process_cluster_scoped_objects(cluster_name_dir, namespace='')


    else:
        print("No connection to a Kubernetes cluster was found, nor does the manual directory with input JSON exist. Terminating the program.\n")
        exit(1)