import java.io.BufferedWriter;
import java.io.File;
import java.io.OutputStreamWriter;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.Arrays;
import java.util.Locale;
import java.util.zip.GZIPOutputStream;
import org.opentripplanner.routing.graph.SerializedGraphObject;
import org.opentripplanner.street.model.edge.StreetEdge;

/**
 * Write every edge of a serialized street graph as one tab-separated line of a gzip file, in the order they are
 * stored. Columns: class, from, to, name, geometry, permission and the other street properties, then
 * walk safety and bicycle safety.
 *
 *   java -cp otp-shaded.jar DumpEdges.java graph.obj edges.tsv.gz
 */
class DumpEdges {

  public static void main(String[] args) throws Exception {
    var saved = SerializedGraphObject.load(new File(args[0]));
    var graph = saved.graph;
    long edges = 0;
    try (
      var out = new BufferedWriter(
        new OutputStreamWriter(new GZIPOutputStream(Files.newOutputStream(Path.of(args[1])), 1 << 16)),
        1 << 20
      )
    ) {
      for (var e : graph.listEdgesInSpatialOrder()) {
        edges++;
        var g = e.getGeometry();
        out.write(e.getClass().getSimpleName() + "\t" + e.getFromVertex().getLabel() + "\t" + e.getToVertex().getLabel());
        out.write("\t" + String.valueOf(e.getName()).replace('\t', ' ').replace('\n', ' '));
        out.write("\t" + (g == null ? "-" : g.getNumPoints() + ":" + Integer.toHexString(Arrays.hashCode(g.getCoordinates()))));
        out.write(String.format(Locale.ROOT, "\t%.3f", e.getDistanceMeters()));
        if (e instanceof StreetEdge s) {
          out.write(
            "\t" + s.getPermission() + "|" + s.getCarSpeed() + "|" + s.isBack() + "|" + s.isWheelchairAccessible() +
              "|" + s.isWalkNoThruTraffic() + "|" + s.isBicycleNoThruTraffic() + "|" + s.isMotorVehicleNoThruTraffic() +
              "|" + s.isStairs() + "|" + s.isLink() + "|" + s.isSlopeOverride() + "|" + s.isRoundabout() + "|" + s.isCrossing() +
              "|" + s.nameIsDerived() + "|" + s.getInAngle() + "|" + s.getOutAngle() + "|" + s.getMaxSlope()
          );
          out.write("\t" + s.getWalkSafetyFactor() + "\t" + s.getBicycleSafetyFactor());
        } else {
          out.write("\t-\t-\t-");
        }
        out.write("\n");
      }
    }
    System.out.println(
      "vertices " + graph.countVertices() + " edges " + edges +
        ", best bicycle safety for the search " + saved.streetRepository.streetModelDetails().bestBikeSafety()
    );
  }
}
