*** Settings ***
Documentation    Site-manager REST API inside the cluster: health, service list, authentication and
...              procedure validation. Only the read procedures list and status are sent.
Library          ../../lib/SiteManagerLibrary.py

*** Test Cases ***
Health Endpoint Answers On The Configured Scheme
    [Tags]    smoke    api    health
    Health Should Succeed

Service List Matches List Procedure
    [Tags]    smoke    api    services
    ${from_get}=     Get Registered Services
    ${from_list}=    Get List Procedure Services
    Service Sets Should Be Equal    ${from_get}    ${from_list}    GET /sitemanager and list procedure services

Request Without Token Is Rejected
    [Tags]    api    auth
    Skip If Front Auth Is Disabled
    Request Without Token Should Be Rejected

Request With Invalid Token Is Rejected
    [Tags]    api    auth
    Skip If Front Auth Is Disabled
    Request With Invalid Token Should Be Rejected

List Procedure Succeeds
    [Tags]    api    procedures
    Get List Procedure Services

Status Procedure Succeeds For A Registered Service
    [Documentation]    Uses the services already registered with site-manager; the suite creates none.
    ...                Skipped when no service is registered.
    [Tags]    api    procedures
    Status Of Registered Service Should Succeed

Status Without Service Is Rejected
    [Tags]    api    procedures
    Status Without Service Should Be Rejected

Unknown Procedure Is Rejected
    [Tags]    api    procedures
    Unknown Procedure Should Be Rejected

Status Of Unknown Service Is Rejected
    [Tags]    api    procedures
    Status Of Unknown Service Should Be Rejected

Sm-Dummy Status Is Reported
    [Documentation]    Optional check. Needs an sm-dummy service deployed and registered with site-manager
    ...                before the run; the suite does not create one. Skipped when none is registered.
    [Tags]    api    sm-dummy
    Sm Dummy Status Should Be Reported
