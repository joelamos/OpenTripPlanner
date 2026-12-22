#!/bin/bash
# Run the new regression tests, compiled with the patch, against a given shaded jar.
#   tests_without_fix.sh <otp-shaded.jar> <application/target/test-classes> <truth.jar> <junit-platform-console-standalone.jar>
java -jar "$4" execute -cp "$2:$3:$1" --disable-banner --details=summary --disable-ansi-colors \
  -c org.opentripplanner.osm.model.OsmRelationTest \
  -c org.opentripplanner.graph_builder.module.osm.storage.OsmDatabaseTest 2>&1 |
  grep -E "JUnit Jupiter:|=>|tests (successful|failed)"
