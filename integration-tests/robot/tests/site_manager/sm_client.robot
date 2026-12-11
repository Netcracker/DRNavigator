*** Settings ***
Documentation    sm-client of the same release runs the read-only commands status and list against the
...              installation and shows the same services as the API.
Library          ../../lib/SiteManagerLibrary.py

*** Test Cases ***
Sm-Client List Shows Registered Services
    [Tags]    sm-client
    ${from_api}=       Get Registered Services
    ${from_client}=    Sm Client List Services
    Service Sets Should Be Equal    ${from_api}    ${from_client}    GET /sitemanager and sm-client list services

Sm-Client Status Shows Registered Services
    [Tags]    sm-client
    ${from_api}=       Get Registered Services
    ${from_client}=    Sm Client Status Services
    Service Sets Should Be Equal    ${from_api}    ${from_client}    GET /sitemanager and sm-client status services
