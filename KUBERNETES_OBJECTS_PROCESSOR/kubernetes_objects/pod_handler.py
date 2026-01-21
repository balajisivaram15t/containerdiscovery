from .common_handler import KubernetesHandler
from typing import List, Dict, Any


class PodHandler:
    def __init__(self, handler: KubernetesHandler) -> None:
        """
        Initialize the PodHandler with a KubernetesHandler instance.

        Args:
            handler (KubernetesHandler): An instance of KubernetesHandler to delegate tasks.
        """
        self.handler = handler

    def process_pod_data(self, pod_objects: Dict[str, Any], config_param: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Processes pod data and extracts relevant information based on the configuration parameters.

        Args:
            pod_objects (dict): The Kubernetes pod objects in JSON format.
            config_param (list): The configuration parameters specifying what data to extract.

        Returns:
            list: A list of dictionaries containing the extracted data.
        """
        extracted_data: List[Dict[str, Any]] = []

        # Iterate over all pods in the provided pod objects
        for pod in pod_objects.get('items', []):  # Safely access 'items' to avoid KeyError
            pod = self.handler.remove_unwanted_annotations(pod)
            base_row: Dict[str, Any] = {}

            # Populate base row from configuration parameters
            for row in config_param:
                if row['Item'] == 'Pod' and not any(
                    row['Location Path Syntax'].startswith(prefix)
                    for prefix in ['.metadata.ownerReferences', '.spec.containers', '.spec.volumes']
                ):
                    value = self.handler.fetch_objectkey_value(pod, row['Location Path Syntax'])
                    base_row[row['Key']] = value if value is not None else 'None'

            # Handle ownerReferences
            owner_references = self.handler.fetch_objectkey_value(pod, '.metadata.ownerReferences')
            if isinstance(owner_references, list) and owner_references:
                base_row['owner name'] = owner_references[0].get('name', 'None')
                base_row['owner kind'] = owner_references[0].get('kind', 'None')

            # Handle containers, ports, env, and resources
            containers = self.handler.fetch_objectkey_value(pod, '.spec.containers')
            if isinstance(containers, list):
                for container in containers:
                    container_row = base_row.copy()  # Start with the base row for each container
                    container_row['container name'] = container.get('name', 'None')
                    container_row['image'] = container.get('image', 'None')

                    # Process ports, env, and volumeMounts
                    ports_value = container.get('ports', [])
                    env_value = container.get('env', [])
                    volume_mounts = container.get('volumeMounts', [])
                    max_len = max(len(ports_value), len(env_value), len(volume_mounts), 1)

                    # Track if this is the first row for appending resources/volumes
                    first_row_idx = None

                    for i in range(max_len):
                        row = container_row.copy()

                        # Handle ports (if available)
                        if i < len(ports_value):
                            row['containerPort'] = ports_value[i].get('containerPort', 'None')
                            row['protocol'] = ports_value[i].get('protocol', 'None')

                        # Handle env variables (if available)
                        if i < len(env_value):
                            row['env name'] = env_value[i].get('name', 'None')
                            row['env value'] = env_value[i].get('value', 'None')

                        if first_row_idx is None:
                            first_row_idx = len(extracted_data)

                        extracted_data.append(row)

                    # Now handle resources in the first row
                    resources_value = container.get('resources', {})
                    limits = resources_value.get('limits', {})
                    requests = resources_value.get('requests', {})

                    if first_row_idx is not None:
                        extracted_data[first_row_idx]['limits cpu'] = limits.get('cpu', 'None')
                        extracted_data[first_row_idx]['limits memory'] = limits.get('memory', 'None')
                        extracted_data[first_row_idx]['requests cpu'] = requests.get('cpu', 'None')
                        extracted_data[first_row_idx]['requests memory'] = requests.get('memory', 'None')

                    # Handle volumeMounts (same logic as env and ports)
                    if volume_mounts and first_row_idx is not None:
                        extracted_data[first_row_idx]['volumeMounts name'] = volume_mounts[0].get('name', 'None')

            # Handle volumes at the Pod level
            volumes = self.handler.fetch_objectkey_value(pod, '.spec.volumes')
            if volumes:
                for volume in volumes:
                    if first_row_idx is not None:
                        extracted_data[first_row_idx]['volumes name'] = volume.get('name', 'None')

                        config_map = volume.get('configMap', {})
                        secret = volume.get('secret', {})
                        pvc = volume.get('persistentVolumeClaim', {})
                        if config_map:
                            extracted_data[first_row_idx]['configMap name'] = config_map.get('name', 'None')
                        elif secret:
                            extracted_data[first_row_idx]['secret name'] = secret.get('secretName', 'None')
                        elif pvc:
                            extracted_data[first_row_idx]['pvc name'] = pvc.get('claimName', 'None')

        return extracted_data
