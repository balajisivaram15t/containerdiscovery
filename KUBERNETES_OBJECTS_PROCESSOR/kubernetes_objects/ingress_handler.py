from .common_handler import KubernetesHandler
from typing import List, Dict, Any, Optional


class IngressHandler:
    def __init__(self, handler: KubernetesHandler) -> None:
        """
        Initialize the IngressHandler with a KubernetesHandler instance.

        Args:
            handler (KubernetesHandler): An instance of KubernetesHandler to delegate tasks.
        """
        self.handler = handler

    def process_ingress_data(self, ingress_objects: Dict[str, Any], config_param: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Processes ingress data and extracts relevant information based on the configuration parameters.

        Args:
            ingress_objects (dict): The Kubernetes ingress objects in JSON format.
            config_param (list): The configuration parameters specifying what data to extract.

        Returns:
            list: A list of dictionaries containing the extracted data.
        """
        extracted_data: List[Dict[str, Any]] = []

        for ingress in ingress_objects.get('items', []):  # Safely access 'items' to avoid KeyError
            ingress = self.handler.remove_unwanted_annotations(ingress)
            base_row: Dict[str, Any] = {}

            # Populate base row from configuration parameters
            for row in config_param:
                if row['Item'] == 'Ingress' and not row['Location Path Syntax'].startswith('.spec.rules'):
                    value = self.handler.fetch_objectkey_value(ingress, row['Location Path Syntax'])
                    base_row[row['Key']] = value if value is not None else 'None'

            # Process rules in .spec.rules
            rules_data = self.handler.fetch_objectkey_value(ingress, '.spec.rules')
            self._process_rules(rules_data, base_row, extracted_data)

        return extracted_data

    def _process_rules(self, rules_data: Optional[List[Dict[str, Any]]], base_row: Dict[str, Any], extracted_data: List[Dict[str, Any]]) -> None:
        """
        Processes the rules in the ingress object.

        Args:
            rules_data (list): The list of rules to process.
            base_row (dict): The base row containing general ingress attributes.
            extracted_data (list): The list to append the processed rule data.
        """
        if isinstance(rules_data, list) and rules_data:
            for rule in rules_data:
                rule_row = base_row.copy()  # Start with the base row for each rule
                rule_row['host'] = rule.get('host', 'None')

                # Process paths under each rule
                http_data = rule.get('http', {}).get('paths', [])
                self._process_paths(http_data, rule_row, extracted_data)
        else:
            # If no rules, append the base row as is
            extracted_data.append(base_row)

    def _process_paths(self, http_data: Optional[List[Dict[str, Any]]], rule_row: Dict[str, Any], extracted_data: List[Dict[str, Any]]) -> None:
        """
        Processes the paths under a rule in the ingress object.

        Args:
            http_data (list): The list of paths to process.
            rule_row (dict): The row containing rule-specific attributes.
            extracted_data (list): The list to append the processed path data.
        """
        if isinstance(http_data, list) and http_data:
            for path_data in http_data:
                path_row = rule_row.copy()
                path_row['http path'] = path_data.get('path', 'None')
                path_row['path type'] = path_data.get('pathType', 'None')

                # Process backend details
                backend_data = path_data.get('backend', {})
                service_data = backend_data.get('service', {})
                path_row['backend service name'] = service_data.get('name', 'None')
                path_row['backend service port'] = service_data.get('port', {}).get('number', 'None')

                extracted_data.append(path_row)
        else:
            # If no paths, append the rule row as is
            extracted_data.append(rule_row)
