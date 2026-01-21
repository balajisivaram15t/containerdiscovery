from .common_handler import KubernetesHandler
from typing import List, Dict, Any


class HPAHandler:
    def __init__(self, handler: KubernetesHandler) -> None:
        """
        Initialize the HPAHandler with a KubernetesHandler instance.

        Args:
            handler (KubernetesHandler): An instance of KubernetesHandler to delegate tasks.
        """
        self.handler = handler

    def process_hpa_data(self, hpa_objects: Dict[str, Any], config_param: List[Dict[str, str]]) -> List[Dict[str, Any]]:
        """
        Processes HPA (HorizontalPodAutoscaler) data and extracts relevant information.

        Args:
            hpa_objects (dict): The Kubernetes HPA objects in JSON format.
            config_param (list): The configuration parameters specifying what data to extract.

        Returns:
            list: A list of dictionaries containing the extracted data.
        """
        extracted_data: List[Dict[str, Any]] = []

        for hpa in hpa_objects.get('items', []):  # Safely access 'items' to avoid KeyError
            hpa = self.handler.remove_unwanted_annotations(hpa)
            base_row: Dict[str, Any] = {}

            # Extract general HPA attributes from config_param
            for row in config_param:
                if row['Item'] == 'HorizontalPodAutoscaler' and not row['Location Path Syntax'].startswith('.spec.metrics') and not row['Location Path Syntax'].startswith('.status.currentMetrics'):
                    value = self.handler.fetch_objectkey_value(hpa, row['Location Path Syntax'])
                    base_row[row['Key']] = value if value is not None else 'None'

            # Process target metrics in spec.metrics
            target_metrics = hpa.get('spec', {}).get('metrics', [])
            self._process_metrics(target_metrics, prefix="target", base_row=base_row, extracted_data=extracted_data)

            # Process current metrics in status.currentMetrics
            current_metrics = hpa.get('status', {}).get('currentMetrics', [])
            self._process_metrics(current_metrics, prefix="current", base_row=base_row, extracted_data=extracted_data)

            # If no metrics are found, just append the base_row with general HPA attributes
            if not target_metrics and not current_metrics:
                extracted_data.append(base_row)

        return extracted_data

    def _process_metrics(
        self, metrics_list: List[Dict[str, Any]], prefix: str, base_row: Dict[str, Any], extracted_data: List[Dict[str, Any]]
    ) -> None:
        """
        Processes metrics (target or current) for an HPA object.

        Args:
            metrics_list (list): The list of metrics to process.
            prefix (str): The prefix to use for the metric type (e.g., "target" or "current").
            base_row (dict): The base row containing general HPA attributes.
            extracted_data (list): The list to append the processed metric data.
        """
        for metric in metrics_list:
            metric_type = metric.get('type', 'None')
            metric_name = None

            # Identify the metric name based on the metric type
            if metric_type == 'Resource':
                metric_name = metric.get('resource', {}).get('name', 'None')
            elif metric_type == 'Pods':
                metric_name = metric.get('pods', {}).get('metric', {}).get('name', 'None')
            elif metric_type == 'Object':
                metric_name = metric.get('object', {}).get('metric', {}).get('name', 'None')

            # Find if there's an existing row with the same metric type and name
            existing_row = None
            for row in extracted_data:
                if row.get('metric type') == metric_type and row.get('metric name') == metric_name:
                    existing_row = row
                    break

            if not existing_row:
                existing_row = base_row.copy()
                existing_row['metric type'] = metric_type
                existing_row['metric name'] = metric_name
                extracted_data.append(existing_row)

            # Fill in metric details based on the type and prefix
            self._fill_metric_details(metric, metric_type, prefix, existing_row)

    def _fill_metric_details(self, metric: Dict[str, Any], metric_type: str, prefix: str, row: Dict[str, Any]) -> None:
        """
        Fills in the metric details for a specific metric type and prefix.

        Args:
            metric (dict): The metric data to process.
            metric_type (str): The type of the metric (e.g., "Resource", "Pods", "Object").
            prefix (str): The prefix to use for the metric type (e.g., "target" or "current").
            row (dict): The row to update with metric details.
        """
        if metric_type == 'Resource':
            row[f'{prefix} type'] = metric.get('resource', {}).get('target', {}).get('type', 'None')
            if prefix == 'target':
                row[f'{prefix} average utilization'] = metric.get('resource', {}).get('target', {}).get('averageUtilization', 'None')
                row[f'{prefix} average value'] = metric.get('resource', {}).get('target', {}).get('averageValue', 'None')
                row[f'{prefix} value'] = metric.get('resource', {}).get('target', {}).get('value', 'None')
            elif prefix == 'current':
                row[f'{prefix} average utilization'] = metric.get('resource', {}).get('current', {}).get('averageUtilization', 'None')
                row[f'{prefix} average value'] = metric.get('resource', {}).get('current', {}).get('averageValue', 'None')
                row[f'{prefix} value'] = metric.get('resource', {}).get('current', {}).get('value', 'None')

        elif metric_type == 'Pods':
            row[f'{prefix} type'] = metric.get('pods', {}).get('target', {}).get('type', 'None')
            if prefix == 'target':
                row[f'{prefix} average value'] = metric.get('pods', {}).get('target', {}).get('averageValue', 'None')
                row[f'{prefix} value'] = metric.get('pods', {}).get('target', {}).get('value', 'None')
            elif prefix == 'current':
                row[f'{prefix} average value'] = metric.get('pods', {}).get('current', {}).get('averageValue', 'None')
                row[f'{prefix} value'] = metric.get('pods', {}).get('current', {}).get('value', 'None')

        elif metric_type == 'Object':
            row[f'{prefix} type'] = metric.get('object', {}).get('target', {}).get('type', 'None')
            if prefix == 'target':
                row[f'{prefix} average value'] = metric.get('object', {}).get('target', {}).get('averageValue', 'None')
                row[f'{prefix} value'] = metric.get('object', {}).get('target', {}).get('value', 'None')
            elif prefix == 'current':
                row[f'{prefix} value'] = metric.get('object', {}).get('current', {}).get('value', 'None')
                row[f'{prefix} average value'] = metric.get('object', {}).get('current', {}).get('averageValue', 'None')

        # Append None for missing fields in both target and current metrics
        for field in [f'{prefix} type', f'{prefix} average utilization', f'{prefix} average value', f'{prefix} value']:
            if field not in row:
                row[field] = 'None'
