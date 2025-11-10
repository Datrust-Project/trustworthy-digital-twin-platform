from flask import Flask, request, jsonify
import subprocess
import threading
import uuid
from collections import defaultdict

app = Flask(__name__)

# storage for ping logs and threads
ping_logs = defaultdict(list)
ping_threads = {}


# function to run ping command
def run_ping(command, log_id):
    process = subprocess.Popen(
        command, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
    )
    for line in iter(process.stdout.readline, ""):
        ping_logs[log_id].append(line.strip().lower())
    process.stdout.close()
    process.wait()


@app.route("/ping", methods=["POST"])
def start_ping():
    # extract parameters from the query string
    data = request.get_json()
    timeout = data.get("timeout")
    host = data.get("host")

    # validate the parameters
    if not timeout:
        return jsonify({"error": "timeout parameter is required."}), 400

    if not host:
        return jsonify({"error": "host parameter is required."}), 400

    # generate a unique id for the ping process
    log_id = str(uuid.uuid4())

    # build the ping command
    command = ["ping", "-D", "-w", str(timeout), host]

    # start the ping in a separate thread
    thread = threading.Thread(target=run_ping, args=(command, log_id))
    thread.start()

    # store the thread reference
    ping_threads[log_id] = thread

    return jsonify({"id": log_id}), 200


@app.route("/logs/<id>", methods=["GET"])
def get_logs(id):
    # check if logs exist for the provided id
    if id not in ping_logs:
        return jsonify({"error": "log id not found."}), 404

    # return the logs as a json response
    return jsonify({"id": id, "logs": ping_logs[id]}), 200


if __name__ == "__main__":
    app.run(debug=True)
