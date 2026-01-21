from .common_handler import KubernetesHandler
from typing import List, Dict, Any


class PVCHandler:
    def __init__(self, handler: KubernetesHandler) -> None:
        """
        Initialize the PVCHandler with a KubernetesHandler instance.

        Args:
            handler (KubernetesHandler): An instance of KubernetesHandler to delegate tasks.
        """
        self.handler = handler

    def process_pvc_data(self, pvc_objects: Dict[str, Any], config_param: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Processes PersistentVolumeClaim (PVC) data and extracts relevant information.

        Args:
            pvc_objects (dict): The Kubernetes PVC objects in JSON format.
            config_param (list): The configuration parameters specifying what data to extract.

        Returns:
            list: A list of dictionaries containing the extracted data.
        """
        extracted_data: List[Dict[str, Any]] = []

        for pvc in pvc_objects.get('items', []):  # Safely access 'items' to avoid KeyError
            pvc = self.handler.remove_unwanted_annotations(pvc)
            base_row: Dict[str, Any] = {}

            # Extract general PVC attributes based on config_param
            for row in config_param:
                if row['Item'] == 'PersistentVolumeClaim' and not row['Location Path Syntax'].startswith('.spec.accessModes'):
                    value = self.handler.fetch_objectkey_value(pvc, row['Location Path Syntax'])
                    base_row[row['Key']] = value if value is not None else 'None'

            # Fetch accessModes if specified in the PVC's spec or status
            access_modes = self.handler.fetch_objectkey_value(pvc, '.spec.accessModes') or self.handler.fetch_objectkey_value(pvc, '.status.accessModes')
            base_row['accessModes'] = ', '.join(access_modes) if access_modes else 'None'

            # Append the processed data to the extracted_data list
            extracted_data.append(base_row)

        return extracted_data

