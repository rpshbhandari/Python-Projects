import requests, re, json, urllib.parse
from typing import Tuple, Optional, Any, Dict
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler("search_pan.log"),  # Log to a file named search_pan.log
        logging.StreamHandler()  # Log to the console
    ]
)
logger = logging.getLogger(__name__)

TIMEOUT_SECONDS = 30


def _json_list(text: str) -> list:
    """Parse the list in a response: everything from the first "[" to the last "]"."""
    start, end = text.find("["), text.rfind("]")
    if start == -1 or end < start:
        raise ValueError("No list found in the response.")
    return json.loads(text[start:end + 1])


#main class
class IRD():
    SEARCH_URL = 'https://ird.gov.np/pan-search'
    PAN_DETAILS_URL = 'https://ird.gov.np/statstics/getPanSearch'
    LOGIN_URL = "https://taxpayerportal.ird.gov.np/Handlers/E-SystemServices/Taxpayer/TaxPayerValidLoginHandler.ashx"
    RESOURCE_VATRETURN_URL = "https://taxpayerportal.ird.gov.np/Handlers/VAT/VatReturnsHandler.ashx?method=GetVatReturnList"
    CURRENT_DATE_URL = "https://taxpayerportal.ird.gov.np/Handlers/Common/DateHandler.ashx?method=GetCurrentDate"
    
    def __init__(self, pan_no, password=''):
        self.pan_no = pan_no
        self.password = password
        
    
    # get the Captcha first and solve it
    def _get_captcha_and_cookie(self) -> Tuple[str, int, Dict[str, str]]:

        try:
            response = requests.get(self.SEARCH_URL, timeout=TIMEOUT_SECONDS)
            response.raise_for_status()  # Check for HTTP errors
        except requests.RequestException as e:
            logger.error(f"Error connecting to {self.SEARCH_URL} for captcha and cookie and token: {e}")
            raise ValueError(f"Error connecting to {self.SEARCH_URL}: {e}")
        
        cookies_dict = requests.utils.dict_from_cookiejar(response.cookies)
        logger.info("Successfully connected and retrieved cookies.")

            
        captcha_match = re.search(r"What is [0-9]\+[0-9]", response.text)

        token_match = re.search(r'name="_token" value="([^"]+)"', response.text)

        if not captcha_match or not token_match:
            logger.error("Captcha or token not found in the response.")
            raise ValueError("Captcha or token not found.")

        # # Extract the numbers from the expression
        numbers = re.findall(r'\d+', captcha_match.group())

        # # Convert the numbers to integers
        num1, num2 = map(int, numbers)

        token = token_match.group(1)
        captcha = num1 + num2
        return token, captcha, cookies_dict

    # get the json data using the token, captcha and cookies
    def get_pan_details(self) -> Optional[Dict[str, Any]]:
        # # # Define the login URL and credentials
        self.__token, self.__captcha, self.__cookies_dict = self._get_captcha_and_cookie()
        
        login_payload = {
            "_token": self.__token,
            "pan": self.pan_no,
            "captcha": self.__captcha
        }

        try:
            res = requests.post(url= self.PAN_DETAILS_URL,json=login_payload, cookies= self.__cookies_dict, timeout=TIMEOUT_SECONDS)
            res.raise_for_status()
        except requests.RequestException as e:
            logger.error(f"Error posting to {self.PAN_DETAILS_URL}: {e}")
            return None

        try:
            details = res.json()
        except ValueError:
            logger.error("The server did not answer with JSON.")
            return None

        if not details:
            logger.warning("Received an empty response from the server.")
            return None
        
        return details

    
    
    def _check_login(self) -> bool:
        login_payload = {
            "pan": self.pan_no,
            "TPName": self.pan_no,
            "TPPassword": self.password,
            "formToken": "a",
            "pIP": "27.34.68.199",
            "LoginType": "NOR"
        }
        
        # Create a session to persist cookies across requests
        self.session = requests.Session()

            # Step 1: Send a POST request to the login page
        login_response = self.session.post(self.LOGIN_URL, data=login_payload, timeout=TIMEOUT_SECONDS)
        if not "User Login Succcessful" in login_response.text:
            logger.warning("Login unsuccessful.")
            return False
        
        return True
    
    def _get_resource_vatreturn(self) -> Optional[str]:
        
        # Step 2: Make a GET request to the desired resource
        resource_response = self.session.get(self.RESOURCE_VATRETURN_URL, timeout=TIMEOUT_SECONDS)
        if not resource_response.status_code == 200:
            return None
        
        original_data = _json_list(resource_response.text)

        # Initialize a list to store the additional JSON responses
        additional_responses = []

        # Create a dictionary to store the merged data
        merged_data = {}
        
        for item in original_data:
            # Get the SubmissionNo from the original JSON response
            submission_no = item.get("SubmissionNo")
            if submission_no:
                # Construct the URL for the additional JSON response
                additional_url = f"https://taxpayerportal.ird.gov.np/Handlers/Vat/VatReturnsHandler.ashx?method=GetVatReturn&SubNo={submission_no}"
                # print(additional_url)

                # Make a GET request to the additional URL
                additional_response = self.session.get(additional_url, timeout=TIMEOUT_SECONDS)
                if additional_response.status_code == 200:
                    # Remove everything before the first "[" and after the last "]"
                    json_start = additional_response.text.find(":{")
                    json_end = additional_response.text.rfind("},")
                    trimmed_json = additional_response.text[json_start:json_end + 1][1:]
                    trimmed_json = "[" + trimmed_json + "]"


                    # Parse the trimmed JSON
                    additional_data = json.loads(trimmed_json)

                    # Populate the merged_data dictionary
                    for entry in original_data:
                        submission_no = entry["SubmissionNo"]
                        merged_data[submission_no] = entry

                    for entry in additional_data:
                        submission_number = entry["SubmissionNumber"]
                        if submission_number in merged_data:
                            merged_data[submission_number].update(entry)



    # Convert the merged_data dictionary to a list of merged entries
        # merged_data_list = list(merged_data.values())
        json_data = json.dumps(merged_data)
        return json_data
    
    
    def get_vat_details(self) -> Optional[str]:
        """VAT returns as a JSON string, keyed by submission number."""
        if not self._check_login():
            return None    
        return self._get_resource_vatreturn()
    
    def _get_curr_date(self) -> str:
        #get today's date
        dateresponse = requests.get(self.CURRENT_DATE_URL, timeout=TIMEOUT_SECONDS)
        match = re.search(r'"NepaliDate":"(\d{4}\.\d{2}\.\d{2})"', dateresponse.text)
        if not match:
            raise ValueError("Could not read the current Nepali date.")
        nepali_date = match.group(1)[:10]
        return nepali_date
        
    def get_etds_details(self) -> Optional[list]:
        if not self._check_login():
            return None
        
        # Check if the login was successful based on the response content
        base_url = "https://taxpayerportal.ird.gov.np/Handlers/TDS/GetTransactionHandler.ashx"
        nepali_date = self._get_curr_date()
        # Define the payload data
        payload = {
            "method": "GetWithholderRecs",
            "_dc": "1706364195083",
            "objWith": json.dumps(
                {"WhPan": str(self.pan_no), "FromDate": "2060.01.01", "ToDate": nepali_date},
                separators=(",", ":"),
            ),
            "page": 1,
            "start": 0,
            "limit": 25
        }
        # Encode the payload as a query string
        encoded_payload = urllib.parse.urlencode(payload)
        resource_url = f"{base_url}?{encoded_payload}"

        # Step 2: Make a GET request to the desired resource
        resource_response = self.session.get(resource_url, timeout=TIMEOUT_SECONDS)
        if resource_response.status_code != 200:
            logger.error(f"Could not get the list of submissions: status {resource_response.status_code}")
            return None
        original_data = _json_list(resource_response.text)

        ### getting the TRANSACTION DETAILS
        # Initialize an empty list to store the transactionInfo
        transactionInfo = []

        # Loop through each item in the original_data
        for item in original_data:
            TranNo = item["TranNo"]

            # Define the payload
            payload = {
                "method": "GetTrans",
                "objIns": {
                    "TransNo": TranNo,
                    "RecStatus": "V",
                    "FromDate": "1",
                    "ToDate": "500"
                },
                "formToken": "a"
            }

            # Define the URL
            base_url = "https://taxpayerportalb.ird.gov.np:8081/Handlers/TDS/InsertTransactionHandler.ashx"

            # Encode the payload as a query string
            encoded_payload = urllib.parse.urlencode(payload)
            resource_url = f"{base_url}?{encoded_payload}"

            try:
                # Send a POST request to the URL with the payload
                response = requests.post(resource_url, timeout=TIMEOUT_SECONDS)

                # Check if the request was successful (status code 200)
                if response.status_code == 200:
                    each_response = _json_list(response.text)

                    # Append the response to the transactionInfo list
                    transactionInfo.append(each_response)

                else:
                    logger.error(f"Request for TranNo {TranNo} failed with status code {response.status_code}")
            except (requests.exceptions.RequestException, ValueError) as e:
                logger.error(f"Request for TranNo {TranNo} failed with an exception: {e}")

        # At this point, transactionInfo contains the JSON responses for each TranNo
        # You can access the data as needed

        # Initialize an empty list to store the formatted data
        formatted_data = []

        # Extract column names dynamically from the JSON data
        if transactionInfo:
            columns = set()
            for level1_item in transactionInfo:
                for level2_item in level1_item:
                    columns.update(level2_item.keys())

            # Create a list of dictionaries with dynamic column names
            for level1_item in transactionInfo:
                for level2_item in level1_item:
                    formatted_item = {"Level 1": level2_item.get("RowNumber")}
                    for column in columns:
                        formatted_item[column] = level2_item.get(column)
                    formatted_data.append(formatted_item)

        return formatted_data
    
if __name__ == '__main__':
    try:
        ird_instance = IRD(pan_no=500091452)
        pan_details = ird_instance.get_pan_details()
        if pan_details:
            logger.info(f"PAN details: {pan_details}")
        else:
            logger.warning("PAN details could not be retrieved.")
    except Exception as e:
        logger.error(f"An error occurred: {e}")
