*** Settings ***
Documentation    Site-manager answers through the Ingress or HTTPRoute host, when the chart creates one.
Library          ../../lib/SiteManagerLibrary.py

*** Test Cases ***
Health Endpoint Answers Through The External Host
    [Tags]    external-host
    External Host Health Should Succeed
