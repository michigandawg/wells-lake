# Earthdata authorization for Sahara Location

## What authorization changes

Earthdata application authorization is an OAuth permission. It allows the selected NASA application to use the Earthdata profile and, when applicable, complete authenticated data access. It does not copy data to the Sahara project, create a Termux credential, authorize Google Earth Engine, or give ChatGPT access to the Earthdata account.

The project still needs a protected Earthdata bearer token or another supported Earthdata authentication method for command line downloads. Catalogue searches are performed before authentication whenever the service permits it.

## Required production authorizations

Authorize these applications if they are visible and not already listed under Authorized Apps.

1. `Alaska Satellite Facility NISAR Data Access`

   Required for NISAR L band downloads and the NISAR cloud credentials endpoint.

2. `ASF Datapool products`

   Required or useful for authenticated downloads from the production ASF product archive, including supported ALOS PALSAR holdings.

3. Production ASF Vertex or ASF Data Search authorization

   Open the production [ASF Vertex](https://search.asf.alaska.edu/) site and select Sign In. Accept the Earthdata authorization and ASF end user agreement when prompted. This creates the production ASF session used by Vertex and HyP3 interfaces. The display name can change, so use the production Vertex sign in rather than approving a similarly named development client.

## Optional production authorizations

1. `asf_harmony`

   Authorize only if the project uses production NASA Harmony transformation or subsetting. NISAR Harmony capabilities are still developing and must be checked collection by collection.

2. Production HyP3 authorization

   Authorize through production Vertex only if the project submits Sentinel 1 on demand processing jobs. HyP3 currently provides on demand processing for Sentinel 1 rather than a general NISAR archaeology processor.

3. Earthdata Search

   Authorization normally occurs automatically when signing into the production Earthdata Search site. It is useful for manually confirming NISAR search results.

## Do not authorize merely for this project

These entries are development, testing, monitoring, ingestion, or internal processing clients. They do not provide useful end user data access for Sahara Location.

1. `Alaska Satellite Facility Processing Pipeline`

2. `ASF Cumulus Ingest`

3. `ASF Harmony Development`

4. `ASF HyP3 Monitor`

5. `ASF Prototype`

6. `asftestaccessclient`

If one is already authorized, it does not improve project access. It can be revoked unless another known workflow requires it.

## Separate accounts and approvals

Earth Engine authorization is separate from Earthdata. Google Earth Engine requires a Google Cloud project with the Earth Engine API enabled and registered for the applicable use category.

USGS EarthExplorer authorization is separate and is used for CORONA and HEXAGON historical imagery.

Copernicus Data Space authorization is separate and is used for Sentinel browsing, APIs, and cloud processing.

JAXA and ISRO services use their own access systems. NISAR S band products hosted by ISRO are not unlocked by NASA Earthdata approvals.

## Token setup in Termux

Earthdata user tokens are currently valid for 60 days and an account can hold at most two valid tokens. Generate one from the Earthdata profile only when the project is ready to test authenticated access.

Never paste the token into ChatGPT, a Codex prompt, GitHub, project configuration, or a command line argument. In Termux Debian, create this file interactively:

`~/.config/sahara_location/earthdata_token`

Set its permission mode to `0600`. The Sahara command line reads the token from that file, validates access without printing it, and reports only accepted or rejected status.

## Access test order

1. Confirm the two required applications appear under Authorized Apps.

2. Sign into production ASF Vertex once and accept the ASF end user agreement and Study Area requirement if shown.

3. Generate or reuse one Earthdata bearer token.

4. Store it in the protected Termux file.

5. Run `sahara-location validate-earthdata`.

6. Run a small NISAR GCOV metadata search and inspect its manifest before approving any download.

## Official documentation

1. [Earthdata application authorization](https://urs.earthdata.nasa.gov/documentation/for_users/what_is_app_auth)

2. [Earthdata preauthorization](https://urs.earthdata.nasa.gov/documentation/for_users/how_to_preauth_app)

3. [Earthdata token management](https://urs.earthdata.nasa.gov/documentation/for_users/user_token)

4. [NISAR data access overview](https://nisar-docs.asf.alaska.edu/access-overview/)

5. [NISAR access through ASF Search](https://nisar-docs.asf.alaska.edu/asf-search/)

6. [ASF HyP3 authentication](https://hyp3-docs.asf.alaska.edu/hyp3-docs/using/authentication/)
