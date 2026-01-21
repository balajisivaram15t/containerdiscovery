import csv
import json
import os
import subprocess
import pandas as pd
from functools import wraps
from typing import List, Dict, Optional, Union

def handle_exceptions(func):
    """Decorator to handle common exceptions in subprocess calls."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except subprocess.CalledProcessError as e:
            print(f"Error executing command: {e.stderr.strip()}")
        except json.JSONDecodeError:
            print("Error parsing JSON data.")
        except Exception as e:
            print(f"Unexpected error: {str(e)}")
        return None
    return wrapper

class KubernetesHandler:
    def __init__(self):
        self.cluster_name: Optional[str] = None
        self.processing_cluster_scoped_objects: bool = False
        self.user_selected_cluster_objects: Optional[List[str]] = None
        self.CLUSTER_SCOPED_OBJECTS = [
            'Namespace', 'Node', 'PersistentVolume', 'StorageClass', 'NodeMetricsList', 'PodMetricsList'
        ]
        self.METRICS_SERVER_OBJECTS = ['NodeMetricsList', 'PodMetricsList']

    @handle_exceptions
    def load_config_param(self, csv_file: str) -> List[Dict[str, str]]:
        """
        Load configuration parameters from a CSV file.

        Args:
            csv_file (str): Path to the CSV file.

        Returns:
            List[Dict[str, str]]: A list of dictionaries representing the CSV rows.
        """
        with open(csv_file, 'r') as config_param_file:
            load_csv = csv.DictReader(config_param_file)
            return [row for row in load_csv]

    @handle_exceptions
    def load_input_kube_object(self, json_file: str) -> Dict:
        """
        Load Kubernetes object data from a JSON file.

        Args:
            json_file (str): Path to the JSON file.

        Returns:
            Dict: The parsed JSON data as a dictionary.
        """
        with open(json_file, 'r') as input_json:
            return json.load(input_json)

    @handle_exceptions
    def check_k8s_cluster_connection(self, timeout: int = 60) -> bool:
        """
        Check if the Kubernetes cluster connection is active.

        Args:
            timeout (int): Timeout for the connection check.

        Returns:
            bool: True if the connection is active, False otherwise.
        """
        result = subprocess.run(["kubectl", "version"], capture_output=True, text=True, check=True)
        return "Server Version" in result.stdout

    @handle_exceptions
    def get_cluster_name_from_current_context(self) -> Optional[str]:
        """
        Retrieve the cluster name from the current Kubernetes context.

        Returns:
            Optional[str]: The cluster name, or None if it cannot be retrieved.
        """
        kubeconfig = subprocess.run(
            ["kubectl", "config", "view", "--minify", "--output=json"],
            capture_output=True, text=True, check=True
        ).stdout
        kubeconfig_data = json.loads(kubeconfig)
        self.cluster_name = kubeconfig_data["contexts"][0]["context"]["cluster"]
        return self.cluster_name

    @handle_exceptions
    def kubectl_read_and_save_k8s_objects(
        self, cluster_name_dir: str, ns_input: str, object_types: Dict[str, str], input_json_dir: str, input_yaml_dir: str
    ) -> None:
        """
        Fetch and save Kubernetes objects in JSON and YAML formats.

        Args:
            cluster_name_dir (str): Directory for the cluster.
            ns_input (str): Namespace input.
            object_types (Dict[str, str]): Mapping of resource types to their names.
            input_json_dir (str): Directory for JSON files.
            input_yaml_dir (str): Directory for YAML files.

        Returns:
            None
        """
        def run_kubectl_command(resource_type_exec, kube_obj_item, output_format):
            # Case 1: Namespaced resources
            if ns_input and kube_obj_item not in self.CLUSTER_SCOPED_OBJECTS:
                command = ["kubectl", "get", resource_type_exec, "-n", ns_input, f"-o{output_format}"]

            # Case 2: Cluster-scoped non-metrics
            elif kube_obj_item in self.user_selected_cluster_objects and kube_obj_item not in self.METRICS_SERVER_OBJECTS:
                command = ["kubectl", "get", resource_type_exec, f"-o{output_format}"]

            # Case 3: Metrics server objects
            elif kube_obj_item in self.METRICS_SERVER_OBJECTS and kube_obj_item in self.user_selected_cluster_objects:
                command = ["kubectl", "get", "--raw", f"/apis/metrics.k8s.io/v1beta1/{resource_type_exec}"]
            else:
                print("Invalid namespace input or resource type. Please provide a valid namespace.")
                return None
            return subprocess.run(command, capture_output=True, text=True, check=True)

        def save_file(directory, file_name, content, is_json=False):
            os.makedirs(directory, exist_ok=True)
            file_path = os.path.join(directory, file_name)
            with open(file_path, "w") as file:
                if is_json:
                    json.dump(content, file, indent=4)
                else:
                    file.write(content)
            return file_path

        saved_json_files = []
        saved_yaml_files = []

        for kube_item, resource_type in object_types.items():

            directory_json = os.path.join(cluster_name_dir, input_json_dir)
            directory_yaml = os.path.join(cluster_name_dir, input_yaml_dir)

            try:
                result_json = run_kubectl_command(resource_type, kube_item, "json")
                if result_json and result_json.stdout:
                    json_content = json.loads(result_json.stdout)
                    save_file(directory_json, f"{kube_item}.json", json_content, is_json=True)
                    saved_json_files.append(kube_item)
            except subprocess.CalledProcessError as e:
                print(f"Error fetching JSON for {resource_type}: {e.stderr.strip()}\n")
            except json.JSONDecodeError:
                print(f"Failed to decode JSON for {resource_type}\n")
            except Exception as e:
                print(f"Unexpected error while saving JSON for {resource_type}: {str(e)}\n")

            try:
                result_yaml = run_kubectl_command(resource_type, kube_item, "yaml")
                if result_yaml and result_yaml.stdout:
                    save_file(directory_yaml, f"{kube_item}.yml", result_yaml.stdout)
                    saved_yaml_files.append(kube_item)
            except subprocess.CalledProcessError as e:
                print(f"Error fetching YAML for {resource_type}: {e.stderr.strip()}\n")
            except Exception as e:
                print(f"Unexpected error while saving YAML for {resource_type}: {str(e)}\n")

        if saved_json_files and saved_yaml_files:
            saved_jsons = ",".join(saved_json_files)
            print(
                f"JSON and YAML files for these objects {saved_jsons} have been saved to directories: {input_json_dir} and {input_yaml_dir} respectively...\n")

    def saved_json_files_kube_cluster(
        self, cluster_name_dir: str, namespace: str, input_json_dir: str, csv_file: str, input_yaml_dir: str
    ) -> List[Dict[str, str]]:
        """
        Discover and process JSON files for Kubernetes objects.

        Args:
            cluster_name_dir (str): Directory for the cluster.
            namespace (str): Namespace to process.
            input_json_dir (str): Directory for JSON files.
            csv_file (str): Path to the CSV file.
            input_yaml_dir (str): Directory for YAML files.

        Returns:
            List[Dict[str, str]]: A list of dictionaries containing object type and file path.
        """
        try:
            data = pd.read_csv(csv_file)
            if "Plural" not in data.columns or "Item" not in data.columns:
                raise ValueError("CSV file must contain 'Plural' and 'Item' columns.")
            template_data = dict(zip(data["Item"], data["Plural"]))
            if not self.processing_cluster_scoped_objects:
                object_types = {k: v for k, v in template_data.items() if k not in self.CLUSTER_SCOPED_OBJECTS}
            else:
                object_types = {k: v for k, v in template_data.items() if k in self.user_selected_cluster_objects}
        except Exception as e:
            print(f"Error processing CSV file '{csv_file}': {e}")
            object_types = {}
        objects_to_process = []
        cluster_dir = os.path.join(cluster_name_dir, input_json_dir)
        if self.check_k8s_cluster_connection():
            self.kubectl_read_and_save_k8s_objects(cluster_name_dir, namespace, object_types, input_json_dir, input_yaml_dir)

        if os.path.isdir(cluster_dir):
            print(f"Discovering input JSON files in the directory '{cluster_dir}' to process...\n")
            for item, plural in object_types.items():
                file_path = os.path.join(cluster_dir, f"{item}.json")
                if os.path.isfile(file_path):
                    objects_to_process.append({
                        "type": item,
                        "json_file": file_path
                    })

        else:
            print(f"Error: Directory '{cluster_dir}' does not exist.\n")

        return objects_to_process

    @handle_exceptions
    def remove_unwanted_annotations(self, kube_object: Dict) -> Dict:
        """
        Remove unwanted annotations from a Kubernetes object.

        Args:
            kube_object (Dict): The Kubernetes object.

        Returns:
            Dict: The Kubernetes object with unwanted annotations removed.
        """
        annotations = kube_object.get('metadata', {}).get('annotations', {})
        if 'kubectl.kubernetes.io/last-applied-configuration' in annotations:
            del annotations['kubectl.kubernetes.io/last-applied-configuration']
        return kube_object

    @handle_exceptions
    def fetch_objectkey_value(self, object_data: Dict, path_syntax: str) -> Optional[Union[str, int, float, List, Dict]]:
        """
        Fetch a value from a Kubernetes object using a dot-separated path syntax.

        Args:
            object_data (Dict): The Kubernetes object data.
            path_syntax (str): The dot-separated path to the desired value.

        Returns:
            Optional[Union[str, int, float, List, Dict]]: The value at the specified path, or None if not found.
        """
        keys = path_syntax.strip('.').split('.')
        value = object_data

        for key in keys:
            if isinstance(value, dict):
                value = value.get(key, None)
                if value is None:
                    return None
            if isinstance(value, str):
                value = value.replace('\\', '\\\\')
        return value

    def extract_parent_object_config(
        self, kube_objects: Dict, config_param: List[Dict[str, str]], object_type: str
    ) -> Optional[List[Dict[str, Union[str, int, float]]]]:
        """
        Extract configuration data for parent Kubernetes objects.

        Args:
            kube_objects (Dict): The Kubernetes objects.
            config_param (List[Dict[str, str]]): Configuration parameters.
            object_type (str): The type of Kubernetes object.

        Returns:
            Optional[List[Dict[str, Union[str, int, float]]]]: Extracted configuration data.
        """
        if 'items' in kube_objects and isinstance(kube_objects['items'], list) and not kube_objects['items']:
            return None

        extracted_data = []

        for each_object in kube_objects['items']:
            each_object = self.remove_unwanted_annotations(each_object)
            object_dict = {}
            for row in config_param:
                if row['Item'] == object_type:
                    value = self.fetch_objectkey_value(object_data=each_object, path_syntax=row['Location Path Syntax'])
                    object_dict[row['Key']] = value

            extracted_data.append(object_dict)

        return extracted_data

    @handle_exceptions
    def get_cluster_namespaces(self) -> List[str]:
        """
        Retrieve the list of namespaces in the Kubernetes cluster.

        Returns:
            List[str]: A list of namespace names.
        """
        result = subprocess.run(
            ["kubectl", "get", "ns", "--no-headers", "-o", "custom-columns=:metadata.name"],
            capture_output=True,
            text=True,
            check=True
        )
        return [ns.strip() for ns in result.stdout.splitlines() if ns.strip()]

    def save_objects_to_csv(
            self,
            ns: str,
            extracted_object_data: List[Dict],
            object_type: str,
            output_dir: str,
            config_template: List[Dict]
    ) -> None:
        """
        Save extracted Kubernetes object data to a CSV file, avoiding duplicates:
        - For namespace-scoped: cluster_name + namespace + name
        - For cluster-scoped: cluster_name + name

        Args:
            ns (str): The namespace of the objects (for logging only).
            extracted_object_data (List[Dict]): The extracted object data.
            object_type (str): The type of Kubernetes object.
            output_dir (str): The directory to save the CSV file.
            config_template (List[Dict]): The configuration template for the object type.
        """
        headers = [row['Key'] for row in config_template if row['Item'] == object_type]
        output_file = os.path.join(output_dir, f"{object_type.lower()}_data.csv")
        os.makedirs(output_dir, exist_ok=True)

        if not extracted_object_data:
            df_empty = pd.DataFrame(columns=['cluster_name'] + headers)
            print(f"Items for {object_type} are empty. Saving only file with headers to {output_file}.")
            df_empty.to_csv(output_file, index=False, mode='a', header=not os.path.isfile(output_file))
            return

        is_cluster_scoped = object_type in self.CLUSTER_SCOPED_OBJECTS

        # Prepare new data
        new_rows = []
        for row in extracted_object_data:
            for key, value in row.items():
                if isinstance(value, str):
                    row[key] = value.encode('unicode_escape').decode('utf-8')
            row['cluster_name'] = self.cluster_name
            new_rows.append(row)

        existing_keys = set()
        if os.path.isfile(output_file):
            try:
                df_existing = pd.read_csv(output_file)
                for _, existing_row in df_existing.iterrows():
                    cluster_name = existing_row.get('cluster_name', '')
                    name = existing_row.get('name', '')
                    namespace = existing_row.get('namespace', '')
                    if is_cluster_scoped:
                        key = (cluster_name, name)
                    else:
                        key = (cluster_name, namespace, name)
                    existing_keys.add(key)
            except Exception as e:
                print(f"Error reading existing CSV: {e}")
                pass

        rows_to_save = []
        for row in new_rows:
            cluster_name = row.get('cluster_name', '')
            name = row.get('name', '')
            namespace = row.get('namespace', '')
            if is_cluster_scoped:
                key = (cluster_name, name)
            else:
                key = (cluster_name, namespace, name)
            if key not in existing_keys:
                rows_to_save.append(row)

        if rows_to_save:
            df_to_write = pd.DataFrame(rows_to_save, columns=['cluster_name'] + headers)
            df_to_write.to_csv(output_file, index=False, mode='a', header=not os.path.isfile(output_file))
            print(f"Saved {len(rows_to_save)} new row(s) for {object_type} in {output_file}")
        else:
            print(f"No new rows to write for {object_type}. Skipped appending to {output_file}.")

    def get_kubeconfig_contexts(self) -> List[str]:
        """
        Retrieve the list of Kubernetes contexts from the kubeconfig file.

        Returns:
            List[str]: A list of context names.
        """
        try:
            result = subprocess.run(["kubectl", "config", "get-contexts", "-o", "name"], capture_output=True, text=True, check=True)
            contexts = result.stdout.strip().split("\n")
            return contexts if contexts != [''] else []
        except subprocess.CalledProcessError as e:
            print(f"Error fetching kubeconfig contexts: {e}")
            return []

    def select_kube_context(self, contexts: List[str]) -> Optional[List[str]]:
        """
        Allow the user to select Kubernetes contexts.

        Args:
            contexts (List[str]): Available Kubernetes contexts.

        Returns:
            Optional[List[str]]: Selected contexts, or None if no contexts are available.
        """
        if not contexts:
            print("❌ No Kubernetes contexts available. Please check your configuration.")
            return None

        while True:
            print("\n🔹 Available Kubernetes Contexts:")
            for i, ctx in enumerate(contexts, start=1):
                print(f"   {i}. {ctx}")

            user_input = input(
                "\nEnter the context/cluster numbers you want to pull data from (comma-separated) e.g., 1,3: ").strip()

            if not user_input:
                print("⚠️ No input provided. Please select at least one context.")
                continue

            try:
                selected_indices = [int(x.strip()) - 1 for x in user_input.split(",") if x.strip().isdigit()]

                if any(idx < 0 or idx >= len(contexts) for idx in selected_indices):
                    print("❌ Invalid index selected. Please choose a valid index from the list.")
                    continue

                selected_contexts = [contexts[i] for i in selected_indices]

                print(f"\n✅ Selected contexts: {selected_contexts}")
                return selected_contexts

            except ValueError:
                print("❌ Invalid input. Please enter numeric indices separated by commas.")
                continue

    @handle_exceptions
    def switch_context(self, context: str) -> None:
        """
        Switch to a specific Kubernetes context.

        Args:
            context (str): The context to switch to.

        Returns:
            None
        """
        print(f"\nSwitching to context: {context}")
        subprocess.run(["kubectl", "config", "use-context", context], check=True)

    def get_connection_type(self) -> str:
        """
        Prompt the user to select the connection type.

        Returns:
            str: The selected connection type.
        """
        options = {
            "1": "Connect to Kubernetes cluster via Kubeconfig file",
            "2": "Process the JSON manifests already placed in 'CLUSTER_<cluster-name>' directory"
        }

        while True:
            print("\n🔹 How do you want to proceed? (Refer to README.md for details)")
            for key, value in options.items():
                print(f"  {key}. {value}")

            connection_type = input("\nEnter your choice (1 or 2): ").strip()

            if connection_type in options:
                print(f"✅ Proceeding with option {connection_type}: {options[connection_type]}\n")
                return connection_type

            print("❌ Invalid input. Please enter '1' or '2'. Try again.\n")

    def namespace_exists(self, namespace: str) -> bool:
        """
        Check if a namespace exists in the Kubernetes cluster.

        Args:
            namespace (str): The namespace to check.

        Returns:
            bool: True if the namespace exists, False otherwise.
        """
        try:
            subprocess.run(
                ["kubectl", "get", "pods", "-n", namespace],
                capture_output=True, text=True, check=True
            )
            return True
        except subprocess.CalledProcessError as e:
            if "forbidden" in e.stderr.lower():
                print(f"Permission denied: you dont have access to namespace or Invalid namespace entry '{namespace}'.")
            return False

    def select_namespace(self) -> Union[str, List[str]]:
        """
        Allow the user to select namespaces.

        Returns:
            Union[str, List[str]]: Selected namespaces or '--all-namespaces'.
        """
        namespace_list = self.get_cluster_namespaces()

        if not namespace_list:
            while True:
                input_namespace = input(
                    "Enter the namespace you want to use. "
                    "For multiple namespaces, use format: namespace1,namespace2,..: "
                ).strip()

                selected_namespaces = [ns.strip() for ns in input_namespace.split(",") if ns.strip()]

                valid_namespaces = [ns for ns in selected_namespaces if self.namespace_exists(ns)]
                invalid_namespaces = set(selected_namespaces) - set(valid_namespaces)

                if valid_namespaces:
                    if invalid_namespaces:
                        print(f"Warning: The following namespaces do not exist: {', '.join(invalid_namespaces)}")
                    return valid_namespaces
                else:
                    print("Please enter at least one valid namespace.\n")

        namespace_list.insert(0, "All Namespaces")

        print("\nAvailable Namespaces:")
        for i, ns in enumerate(namespace_list):
            print(f"{i}. {ns}")

        while True:
            user_input = input(
                f"\nEnter the numbers of the namespaces you want to use (comma-separated) e.g., 1,3: "
            ).strip()

            if not user_input:
                print("❌ No input provided. Please select at least one namespace.\n")
                continue

            try:
                raw_entries = [x.strip() for x in user_input.split(",")]

                # Strict check: ensure all entries are valid integers
                if not all(entry.isdigit() for entry in raw_entries):
                    raise ValueError

                selected_indices = [int(x.strip()) for x in user_input.split(",") if x.strip().isdigit()]

                if any(idx < 0 or idx >= len(namespace_list) for idx in selected_indices):
                    print("❌ Invalid selection. Please enter valid numbers from the list.\n")
                    continue

                selected_namespaces = [namespace_list[i] for i in selected_indices]

                return "--all-namespaces" if "All Namespaces" in selected_namespaces else selected_namespaces

            except ValueError:
                print("❌ Invalid input. Please enter numbers separated by commas.\n")

    def cluster_directory_exists(self) -> str:
        """
        Check if the cluster directory exists.

        Returns:
            str: The path to the cluster directory.
        """
        while True:
            self.cluster_name = input(
                "Enter the cluster name that you have json files for.\n"
            )
            MANUAL_COPY_DIR = f"CLUSTER_{self.cluster_name}"
            if os.path.exists(MANUAL_COPY_DIR):
                print(f"Directory {MANUAL_COPY_DIR} found.\n")
                return MANUAL_COPY_DIR

            print(f"❌ Invalid input '{self.cluster_name}'. There is no such directory 'CLUSTER_{self.cluster_name}' exists, please enter right Cluster name.\n")

    def namespace_directory_exists(self, cluster_name_dir: str) -> List[str]:
        """
        Check if namespace directories exist.

        Args:
            cluster_name_dir (str): The cluster directory.

        Returns:
            List[str]: A list of valid namespaces.
        """
        while True:
            namespace_entry = input(
                "Enter the Namespaces for jsons files you copied to manual directory.\n"
                "For multiple namespaces, use: Namespace1, Namespace2 (Case-sensitive).\n"
            )
            namespaces = [ns.strip() for ns in namespace_entry.split(",") if ns.strip()]
            ns_list = []
            invalid_namespaces = []
            invalid_dir_names = []

            for ns in namespaces:
                dir_name = f"{cluster_name_dir}/json_manifests/{ns}_namespace"
                if os.path.exists(dir_name):
                    print(f"Directory {ns} found.\n")
                    ns_list.append(ns)
                else:
                    invalid_namespaces.append(ns)
                    invalid_dir_names.append(dir_name)

            if invalid_namespaces:
                print(f"❌ Invalid input '{', '.join(invalid_namespaces)}'. There is no such namespace directory '{', '.join(invalid_dir_names)}' exists, please enter the correct namespaces.\n")
            else:
                return ns_list

    def check_if_cluster_objects_to_be_processed(self) -> []:
        """
        Check if the object type is cluster-scoped.
        Prompt the user to select cluster-scoped objects to process.
        Returns:
            list: List of selected cluster-scoped objects.
        """
        user_choice = input(
            f"Do you want to process any of cluster scoped objects {self.CLUSTER_SCOPED_OBJECTS} objects? (Y/N): "
        )
        if user_choice.upper() == 'Y':
            self.processing_cluster_scoped_objects = True
            for i, ns in enumerate(self.CLUSTER_SCOPED_OBJECTS):
                print(f"{i}. {ns}")
            while True:
                user_input = input(
                    f"\nEnter the numbers of the cluster scoped objects you want to process (comma-separated) e.g., 1,3: "
                ).strip()

                if not user_input:
                    print("❌ No input provided. Please select at least one object.\n")
                    continue

                try:
                    selected_indices = [int(x.strip()) for x in user_input.split(",") if x.strip().isdigit()]

                    if any(idx < 0 or idx >= len(self.CLUSTER_SCOPED_OBJECTS) for idx in selected_indices):
                        print("❌ Invalid selection. Please enter valid numbers from the list.\n")
                        continue

                    self.user_selected_cluster_objects = [self.CLUSTER_SCOPED_OBJECTS[i] for i in selected_indices]

                    return self.user_selected_cluster_objects

                except ValueError:
                    print("❌ Invalid input. Please enter numbers separated by commas.\n")

        elif user_choice.upper() == 'N':
            print(f"Skipping to process cluster scoped objects...\n")
            return None
        else:
            print("Invalid input. Please enter 'Y' or 'N'.\n")
            return self.check_if_cluster_objects_to_be_processed()


    def convert_raw_json_to_utf8(self, raw_json_file: str) -> None:
        """
        Convert a raw JSON file to UTF-8 encoding and overwrite it,
        but only if it's not already UTF-8.

        Args:
            raw_json_file (str): Path to the raw JSON file.
        """
        encodings_to_try = ['utf-8', 'utf-16', 'utf-16-sig']
        data = None
        original_encoding = None

        for enc in encodings_to_try:
            try:
                with open(raw_json_file, 'r', encoding=enc) as f:
                    data = json.load(f)
                original_encoding = enc
                break
            except (UnicodeDecodeError, json.JSONDecodeError):
                continue

        if data is None:
            print(f"[!] Failed to read file with known encodings: {raw_json_file}")
            return

        if original_encoding == 'utf-8':
            print(f"[i] File already in UTF-8: {raw_json_file}")
            return

        with open(raw_json_file, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)

        print(f"[✓] Successfully converted from {original_encoding} to UTF-8: {raw_json_file}")

