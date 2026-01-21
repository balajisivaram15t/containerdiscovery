import subprocess, json, os

input_dir = "json_manifests"

# List of Kubernetes objects to fetch
object_types = {
    "pods": "Pod",
    "deployments": "Deployment",
    "services": "Service",
    "ingress": "Ingress",
    "configmap": "ConfigMap",
    "replicaset": "ReplicaSet",
    "namespaces": "Namespace",
    "nodes": "Node",
    "daemonsets": "DaemonSet",
    "statefulsets": "StatefulSet",
    "hpa": "HorizontalPodAutoscaler",
    "resourcequotas": "ResourceQuota",
    "storageclass": "StorageClass",
    "pv": "PersistentVolume",
    "pvc": "PersistentVolumeClaim",
}

def get_kubeconfig_contexts():
    """
    Fetch the available Kubernetes contexts from the kubeconfig file.

    :return: List of context names as strings.
    """
    try:
        result = subprocess.run(["kubectl", "config", "get-contexts", "-o", "name"], capture_output=True, text=True, check=True)
        contexts = result.stdout.strip().split("\n")
        return contexts if contexts != [''] else []
    except subprocess.CalledProcessError as e:
        print(f"Error fetching kubeconfig contexts: {e}")
        return []

def select_kube_context(contexts):
    """
    Display available Kubernetes contexts and allow the user to select one or multiple.

    :param contexts: List of available context names.
    :return: List of selected context names.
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
            # Convert user input into list of indices (zero-based)
            selected_indices = [int(x.strip()) - 1 for x in user_input.split(",") if x.strip().isdigit()]

            # Validate indices BEFORE accessing the list
            if any(idx < 0 or idx >= len(contexts) for idx in selected_indices):
                print("❌ Invalid index selected. Please choose a valid index from the list.")
                continue

            # Fetch selected contexts
            selected_contexts = [contexts[i] for i in selected_indices]

            print(f"\n✅ Selected contexts: {selected_contexts}")
            return selected_contexts

        except ValueError:
            print("❌ Invalid input. Please enter numeric indices separated by commas.")
            continue

def switch_context(context):
    """
    Switch to the specified Kubernetes context.

    :param context: The name of the context to switch to.
    """
    print(f"\nSwitching to context: {context}")
    subprocess.run(["kubectl", "config", "use-context", context], check=True)

def check_k8s_cluster_connection(timeout=60):
    """
    Check if the Kubernetes cluster connection is active.

    :param timeout: Maximum time in seconds to wait for the cluster connection.
    :return: True if connected successfully, False otherwise.
    """
    try:
        result = subprocess.run(["kubectl", "version", "--short"], capture_output=True, text=True, check=True)
        if "Server Version" in result.stdout:
            return True
        else:
            return False
    except subprocess.CalledProcessError:
        return False

def get_cluster_name_from_current_context():
    """
    Get the cluster name from the current Kubernetes context.

    :return: Cluster name as a string, or None if not found.
    """
    global cluster_name
    try:
        # Get the kubeconfig details for the current context
        kubeconfig = subprocess.run(
            ["kubectl", "config", "view", "--minify", "--output=json"],
            capture_output=True, text=True, check=True
        ).stdout

        # Parse JSON to extract cluster name
        kubeconfig_data = json.loads(kubeconfig)
        cluster_name = kubeconfig_data["contexts"][0]["context"]["cluster"]

        return cluster_name
    except subprocess.CalledProcessError as e:
        print(f"Error retrieving cluster name: {e}")
        return None
    except (KeyError, IndexError, json.JSONDecodeError) as e:
        print(f"Error parsing kubeconfig: {e}")
        return None

def namespace_exists(namespace):
    """
    Check if a Kubernetes namespace exists.

    :param namespace: Name of the namespace to check.
    :return: True if the namespace exists, False otherwise.
    """
    try:
        subprocess.run(["kubectl", "version"], capture_output=True, text=True, check=True)
        return True  # Namespace exists
    except subprocess.CalledProcessError as e:
        if "forbidden" in e.stderr.lower():
            print(f"Permission denied: you dont have access to namespace or Invalid namespace entry '{namespace}'.")
        return False  # Namespace does not exist or access denied

def select_namespace():
    """
    Display namespaces and allow the user to select one or multiple.

    :return: List of selected namespaces or '--all-namespaces' if all namespaces are selected.
    """
    namespace_list = get_cluster_namespaces()

    if not namespace_list:
        while True:
            input_namespace = input(
                "Enter the namespace you want to use. "
                "For multiple namespaces, use format: namespace1,namespace2,..: "
            ).strip()

            selected_namespaces = [ns.strip() for ns in input_namespace.split(",") if ns.strip()]

            # Validate namespaces
            valid_namespaces = [ns for ns in selected_namespaces if namespace_exists(ns)]
            invalid_namespaces = set(selected_namespaces) - set(valid_namespaces)

            if valid_namespaces:
                if invalid_namespaces:
                    print(f"Warning: The following namespaces do not exist: {', '.join(invalid_namespaces)}")
                return valid_namespaces
            else:
                print("Please enter at least one valid namespace.\n")

    # Add 'All Namespaces' as the first option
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
            selected_indices = [int(x.strip()) for x in user_input.split(",") if x.strip().isdigit()]

            if any(idx < 0 or idx >= len(namespace_list) for idx in selected_indices):
                print("❌ Invalid selection. Please enter valid numbers from the list.\n")
                continue

            selected_namespaces = [namespace_list[i] for i in selected_indices]

            return "--all-namespaces" if "All Namespaces" in selected_namespaces else selected_namespaces

        except ValueError:
            print("❌ Invalid input. Please enter numbers separated by commas.\n")

def get_cluster_namespaces():
    """
    Fetch all namespaces from the Kubernetes cluster.

    :return: List of namespaces as strings.
    """
    try:
        result = subprocess.run(
            ["kubectl", "get", "ns", "--no-headers", "-o", "custom-columns=:metadata.name"],
            capture_output=True,
            text=True,
            check=True
        )
        return [ns.strip() for ns in result.stdout.splitlines() if ns.strip()]
    except subprocess.CalledProcessError as e:
        print(f"Error fetching namespaces: {e}")
        return []

def fetch_and_save_k8s_objects(ns_input, cluster_name_dir):
    """
    Fetch Kubernetes objects for a given namespace and save them as JSON files.

    :param ns_input: The namespace to fetch objects from.
    :param cluster_name_dir: The directory to save the JSON files.
    """
    check_k8s_cluster_connection()
    for read_object, kind in object_types.items():
        if ns_input:
            try:
                command = ["kubectl", "get", read_object, "-n", ns_input, "-o", "json"]
                result = subprocess.run(command, capture_output=True, text=True, check=True)

                output = json.loads(result.stdout)

                output_dir = os.path.join(cluster_name_dir, input_dir, f"{ns_input}_namespace")

                os.makedirs(output_dir, exist_ok=True)
                file_path = os.path.join(output_dir, f"{kind}.json")
                with open(file_path, "w") as file:
                    json.dump(output, file, indent=4)
                print(f"Saved {kind} details to {file_path}")
            except subprocess.CalledProcessError as e:
                print(f"Failed to fetch {kind}: {e.stderr}")
            except json.JSONDecodeError:
                print(f"Failed to decode JSON for {kind}")

if __name__ == "__main__":
    """
    Main entry point of the script. Connects to the Kubernetes cluster, selects contexts and namespaces,
    and fetches Kubernetes objects to save them as JSON files.
    """
    print("\nProgram started...\n")

    contexts = get_kubeconfig_contexts()
    if not contexts:
        print("No Kubernetes contexts found in kubeconfig.")
        exit(1)

    selected_context = select_kube_context(contexts)
    for context in selected_context:
        switch_context(context)

        if check_k8s_cluster_connection():
            # Update the cluster name
            cluster_name = get_cluster_name_from_current_context()
            cluster_name_dir = f"CLUSTER_{cluster_name}"
            print(cluster_name)
            print(f"Connected to the cluster named '{cluster_name}'.\n")

            namespace_entry = select_namespace()

            if namespace_entry == '--all-namespaces':  # Handle all namespaces
                print("Processing objects for all namespaces...")
                namespaces = get_cluster_namespaces()
            else:
                namespaces =  namespace_entry

            for ns in namespaces:
                fetch_and_save_k8s_objects(ns, cluster_name_dir)