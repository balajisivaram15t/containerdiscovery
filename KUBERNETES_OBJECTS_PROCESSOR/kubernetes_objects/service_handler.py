from .common_handler import KubernetesHandler
from typing import List, Dict, Any


class ServiceHandler:
    def __init__(self, handler: KubernetesHandler) -> None:
        """
        Initialize the ServiceHandler with a KubernetesHandler instance.

        Args:
            handler (KubernetesHandler): An instance of KubernetesHandler to delegate tasks.
        """
        self.handler = handler

    def process_service_data(self, service_objects: Dict[str, Any], config_param: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Processes Service data and extracts relevant information based on the configuration parameters.

        Args:
            service_objects (dict): The Kubernetes Service objects in JSON format.
            config_param (list): The configuration parameters specifying what data to extract.

        Returns:
            list: A list of dictionaries containing the extracted data.
        """
        extracted_data: List[Dict[str, Any]] = []

        for service in service_objects.get('items', []):  # Safely access 'items' to avoid KeyError
            service = self.handler.remove_unwanted_annotations(service)
            base_row: Dict[str, Any] = {}

            # Populate base row from configuration parameters
            for row in config_param:
                if row['Item'] == 'Service' and not row['Location Path Syntax'].startswith('.spec.ports'):
                    value = self.handler.fetch_objectkey_value(service, row['Location Path Syntax'])
                    base_row[row['Key']] = value if value is not None else 'None'

            # Process ports in the service
            ports_data = self.handler.fetch_objectkey_value(service, '.spec.ports')
            if isinstance(ports_data, list) and ports_data:
                self._process_ports(ports_data, service, base_row, extracted_data)
            else:
                # If no ports are present, append the base row
                extracted_data.append(base_row)

        return extracted_data

    def _process_ports(
        self, ports_data: List[Dict[str, Any]], service: Dict[str, Any], base_row: Dict[str, Any], extracted_data: List[Dict[str, Any]]
    ) -> None:
        """
        Processes the ports in the service object.

        Args:
            ports_data (list): The list of ports to process.
            service (dict): The service object containing the ports.
            base_row (dict): The base row containing general service attributes.
            extracted_data (list): The list to append the processed port data.
        """
        for port_data in ports_data:
            port_row = base_row.copy()

            # Extract port-specific details
            port_row['ports name'] = port_data.get('name', 'None')
            port_row['ports protocol'] = port_data.get('protocol', 'None')
            port_row['ports port'] = port_data.get('port', 'None')
            port_row['ports targetPort'] = port_data.get('targetPort', 'None')

            # Extract LoadBalancer IP if available
            status_data = self.handler.fetch_objectkey_value(service, '.status.loadBalancer.ingress')
            port_row['LoadBalancer IP'] = status_data[0].get('ip', 'None') if status_data else 'None'

            # Append the new row for each port
            extracted_data.append(port_row)
