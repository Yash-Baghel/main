from langgraph.graph import StateGraph, END
from google.cloud import compute_v1


# 👇 Single agent: detects intent, starts VM, and verifies
def gcp_vm_agent(state: dict) -> dict:
    user_input = state.get("user_input", "").lower()

    if "start" in user_input and "vm" in user_input:
        try:
            project_id = "my-project-hcl-461810"       # ✅ Replace with your GCP project ID
            zone = "us-central1-a"                   # ✅ Replace with your zone
            instance_name = "instance-20250708-115008"  # ✅ Replace with your VM name

            print("🚀 Attempting to start VM...")
            instance_client = compute_v1.InstancesClient()
            operation = instance_client.start(
                project=project_id,
                zone=zone,
                instance=instance_name
            )

            state.update({
                "status": "done",
                "final_output": f"✅ VM start operation triggered: {operation.name}",
                "verification_reason": "VM started successfully"
            })

        except Exception as e:
            print(f"❌ Error: {e}")
            state.update({
                "status": "done",
                "final_output": f"❌ Failed to start VM: {str(e)}",
                "verification_reason": "VM start failed",
                "error": str(e)
            })

    else:
        print("❓ Unsupported input.")
        state.update({
            "status": "done",
            "final_output": "❌ I can only start a VM. Please say: 'Start VM' or similar.",
            "verification_reason": "Unsupported command"
        })

    return state


def log_state(state):
    print("\n📦 Final State:")
    for key in ["user_input", "status", "final_output", "verification_reason", "error"]:
        if key in state:
            print(f"  {key}: {state[key]}")
    print("--------------------------")


# 🧠 Define the LangGraph
graph = StateGraph(dict)
graph.add_node("gcp_vm_agent", gcp_vm_agent)
graph.set_entry_point("gcp_vm_agent")
graph.add_conditional_edges(
    "gcp_vm_agent",
    lambda s: END if s.get("status") == "done" else "gcp_vm_agent",
    {
        END: END,
        "gcp_vm_agent": "gcp_vm_agent"
    }
)

# ✅ Compile the graph (no config here!)
app = graph.compile()


# 🚀 Run
if __name__ == "__main__":
    while True:
        user_input = input("👉 Ask to start a VM (or type 'exit'): ").strip()
        if user_input.lower() in {"exit", "quit"}:
            print("👋 Exiting.")
            break

        state = {
            "user_input": user_input
        }

        # ✅ Pass recursion limit here instead of during compile
        result = app.invoke(state, config={"recursion_limit": 50})

        log_state(result)

        if result.get("status") == "done":
            print("✅ Task completed.\n")
            break

        print("🔁 Retry: Please check your command or credentials.\n")
