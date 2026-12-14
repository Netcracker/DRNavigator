*** Settings ***
Documentation    sm-client of the same release runs the read-only commands status and list against the
...              installation and shows the same services as the API. status shows only the services of the
...              modules in sm-client's flow, which is stateful by default.
Library          ../../lib/SiteManagerLibrary.py

*** Variables ***
${SM_CLIENT_DEFAULT_MODULE}    stateful

*** Test Cases ***
Sm-Client List Shows Registered Services
    [Tags]    sm-client
    ${from_api}=       Get Registered Services
    ${from_client}=    Sm Client List Services
    Service Sets Should Be Equal    ${from_api}    ${from_client}    GET /sitemanager and sm-client list services

Sm-Client Status Shows Registered Services
    [Tags]    sm-client
    ${from_api}=       Get Registered Services    module=${SM_CLIENT_DEFAULT_MODULE}
    ${from_client}=    Sm Client Status Services    ${from_api}
    Service Sets Should Be Equal    ${from_api}    ${from_client}    GET /sitemanager (stateful) and sm-client status services
