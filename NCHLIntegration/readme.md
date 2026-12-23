# NCHL Integration

## Overview

This project is designed to handle secure transaction requests using a PKCS#12 (.pfx) file for signing. It reads configuration from a file, processes transaction details, signs messages, and sends HTTP requests with the signed data. It also includes logging for tracking and debugging purposes.

## Prerequisites

- Python 3.10 or newer
- Required Python packages (see `requirements.txt`)

## Installation

1. **Clone the repository:**

    ```bash
    git clone https://github.com/rpshbhandari/Python-Projects.git
    cd Python-Projects/NCHLIntegration
    ```

2. **Create and activate a virtual environment:**

    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows use `venv\Scripts\activate`
    ```

3. **Install the required packages:**

    ```bash
    pip install -r requirements.txt
    ```

## Configuration

Copy the template and fill it in. Git ignores `config/config.json` and certificate files, so your credentials stay on your machine.

```bash
cp config/config.example.json config/config.json
```

It contains these settings:

- **PKCS#12 File Path:** Path to the PKCS#12 (.pfx) file used for signing.
- **PKCS#12 Password:** Password for the .pfx file.
- **Request URL:** URL where the POST request will be sent.
- **Transaction Details:** Details of the transaction to be signed and sent.
- **HTTP Headers:** Headers for the HTTP request.
- **Authentication:** Credentials for authenticating the request.
- **Log File Path:** Path to the log file where application logs will be stored.

```json
{
    "pfx_path": "path/to/your/credentials.pfx",
    "pfx_password": "your_pfx_password",
    "url": "https://example.com/api/endpoint",
    "transaction_details": {
        "merchantId": "your_merchant_id",
        "appId": "your_app_id",
        "referenceId": "your_reference_id",
        "txnAmt": "your_transaction_amount"
    },
    "headers": {
        "Content-Type": "application/json"
    },
    "auth": {
        "username": "your_username",
        "password": "your_password"
    },
    "log_file": "path/to/your/logfile.log"
}

```

The fields in `transaction_details` are signed in the order you write them, so keep the order NCHL specifies.

## Usage

To execute the main script and perform the transaction request, run:

```bash
python src/main.py
```

The script will:

1. Load configuration from `config/config.json`.
2. Create a message from transaction details.
3. Sign the message using the PKCS#12 file.
4. Prepare the payload and send a POST request.
5. Log the response. The signed payload itself is not logged.

## Logging

Logs are managed according to the configuration specified in the `config/config.json` file. By default, logs are written to both a file and the console.

## Tests

The tests make a throwaway certificate and mock the HTTP call, so nothing is sent to NCHL.

```bash
python -m unittest discover tests
```

## Folder Structure
```
NCHLIntegration/
├── config/
│   ├── __init__.py
│   ├── config_loader.py
│   ├── config.example.json
│   └── config.json          (yours, not in git)
├── src/
│   ├── main.py
│   └── signing.py
├── tests/
│   └── test_nchl.py
├── readme.md
└── requirements.txt
```

## Development

To contribute or modify the code:

1. Create a new branch:

    ```bash
    git checkout -b <branch-name>
    ```

2. Make your changes and commit them:

    ```bash
    git add .
    git commit -m "Description of changes"
    ```

3. Push to the remote repository:

    ```bash
    git push origin <branch-name>
    ```

4. Open a pull request on GitHub.


## License

This project is licensed under the MIT License.
