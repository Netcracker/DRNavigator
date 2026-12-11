*** Settings ***
Documentation    Site-manager and paas-geo-monitor pods are Running and Ready.
Library          ../../lib/SiteManagerLibrary.py

*** Variables ***
${POD_WAIT}      2 min
${POD_RETRY}     10 s

*** Test Cases ***
Site-Manager Pods Are Running And Ready
    [Tags]    smoke    pods
    Wait Until Keyword Succeeds    ${POD_WAIT}    ${POD_RETRY}    Pods Should Be Running And Ready    site-manager

Paas-Geo-Monitor Pods Are Running And Ready
    [Tags]    pods    paas-geo-monitor
    Skip If Paas Geo Monitor Is Not Installed
    Wait Until Keyword Succeeds    ${POD_WAIT}    ${POD_RETRY}    Pods Should Be Running And Ready    paas-geo-monitor
