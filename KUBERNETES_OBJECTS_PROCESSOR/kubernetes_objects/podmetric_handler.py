from .common_handler import KubernetesHandler
from typing import List, Dict, Any


class PodUsageHandler:
    def __init__(self, handler: KubernetesHandler) -> None:
        """
        Initialize the PVHandler with a KubernetesHandler instance.

        Args:
            handler (KubernetesHandler): An instance of KubernetesHandler to delegate tasks.
        """
        self.handler = handler

    def process_pod_metric_data(self, pod_metrics: Dict[str, Any], config_param: List[Dict[str, str]]) -> List[
        Dict[str, Any]]:
        extracted_data: List[Dict[str, Any]] = []

        for metrics in pod_metrics.get('items', []):
            metrics = self.handler.remove_unwanted_annotations(metrics)

            # Extract pod-level data
            pod_base_row: Dict[str, Any] = {}
            for row in config_param:
                if row['Item'] == 'PodMetricsList' and not row['Location Path Syntax'].startswith('.containers'):
                    value = self.handler.fetch_objectkey_value(metrics, row['Location Path Syntax'])
                    pod_base_row[row['Key']] = value if value is not None else 'None'

            # Process each container
            container_metrics = self.handler.fetch_objectkey_value(metrics, '.containers')
            if container_metrics:
                for container in container_metrics:
                    container_row = pod_base_row.copy()

                    # Manually extract container-level values
                    for row in config_param:
                        if row['Item'] == 'PodMetricsList' and row['Location Path Syntax'].startswith('.containers'):
                            if row['Location Path Syntax'] == '.containers.name':
                                container_row[row['Key']] = container.get('name', 'None')
                            elif row['Location Path Syntax'] == '.containers.usage.cpu':
                                container_row[row['Key']] = container.get('usage', {}).get('cpu', 'None')
                            elif row['Location Path Syntax'] == '.containers.usage.memory':
                                container_row[row['Key']] = container.get('usage', {}).get('memory', 'None')
                            else:
                                # fallback for other container fields
                                value = self.handler.fetch_objectkey_value(container, row['Location Path Syntax'])
                                container_row[row['Key']] = value if value is not None else 'None'

                    extracted_data.append(container_row)

        return extracted_data



