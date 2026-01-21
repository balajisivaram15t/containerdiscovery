from .common_handler import KubernetesHandler
from typing import List, Dict, Any


class ReplicaSetHandler:
    def __init__(self, handler: KubernetesHandler) -> None:
        """
        Initialize the ReplicaSetHandler with a KubernetesHandler instance.

        Args:
            handler (KubernetesHandler): An instance of KubernetesHandler to delegate tasks.
        """
        self.handler = handler

    def process_replicaset_data(self, replicaset_objects: Dict[str, Any], config_param: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Processes ReplicaSet data and extracts relevant information based on the configuration parameters.

        Args:
            replicaset_objects (dict): The Kubernetes ReplicaSet objects in JSON format.
            config_param (list): The configuration parameters specifying what data to extract.

        Returns:
            list: A list of dictionaries containing the extracted data.
        """
        extracted_data: List[Dict[str, Any]] = []

        for rs in replicaset_objects.get('items', []):  # Safely access 'items' to avoid KeyError
            rs = self.handler.remove_unwanted_annotations(rs)
            base_row: Dict[str, Any] = {}
            owner_references: List[Dict[str, Any]] = []

            # Populate base row from configuration parameters
            for row in config_param:
                if row['Item'] == 'ReplicaSet':
                    value = self.handler.fetch_objectkey_value(rs, row['Location Path Syntax'])

                    # Handle non-list values
                    if not isinstance(value, list):
                        base_row[row['Key']] = value if value is not None else 'None'

                    # Handle ownerReferences if it's a list
                    if isinstance(value, list) and row['Key'] in ['ownerReferences kind', 'ownerReferences name']:
                        owner_references = value

            # Process ownerReferences if present
            if owner_references:
                self._process_owner_references(owner_references, base_row, extracted_data)
            else:
                # If no ownerReferences, append the base row as is
                extracted_data.append(base_row)

        return extracted_data

    def _process_owner_references(
        self, owner_references: List[Dict[str, Any]], base_row: Dict[str, Any], extracted_data: List[Dict[str, Any]]
    ) -> None:
        """
        Processes ownerReferences for a ReplicaSet object.

        Args:
            owner_references (list): The list of ownerReferences to process.
            base_row (dict): The base row containing general ReplicaSet attributes.
            extracted_data (list): The list to append the processed ownerReference data.
        """
        for item in owner_references:
            kind_value = item.get('kind', 'None')
            name_value = item.get('name', 'None')
            owner_row = base_row.copy()
            owner_row['ownerReferences kind'] = kind_value
            owner_row['ownerReferences name'] = name_value
            extracted_data.append(owner_row)

