import java.io.File;
import java.util.ArrayList;
import java.util.Arrays;
import java.util.List;
import org.opentripplanner.graph_builder.issue.api.DataImportIssueStore;
import org.opentripplanner.graph_builder.module.osm.storage.OsmDatabase;
import org.opentripplanner.osm.DefaultOsmProvider;
import org.opentripplanner.osm.model.OsmNode;
import org.opentripplanner.osm.model.OsmRelation;
import org.opentripplanner.osm.model.OsmWay;

/**
 * Time the check that decides whether a relation is a cycling route, on every relation of an
 * extract. This is the only work the change adds for relations that are not shared cycling routes.
 *
 *   java -cp otp-shaded.jar RouteParsing.java extract.osm.pbf
 */
class RouteParsing {

  public static void main(String[] args) {
    List<OsmRelation> relations = new ArrayList<>();
    new DefaultOsmProvider(new File(args[0]), false).readOsm(
      new OsmDatabase(DataImportIssueStore.NOOP) {
        @Override
        public void addRelation(OsmRelation relation) {
          relations.add(relation);
        }

        @Override
        public void addWay(OsmWay way) {}

        @Override
        public void addNode(OsmNode node) {}
      }
    );
    int rounds = 500;
    double[] micros = new double[40];
    int found = 0;
    for (int sample = -20; sample < micros.length; sample++) {
      long start = System.nanoTime();
      for (int i = 0; i < rounds; i++) {
        found = 0;
        for (var relation : relations) {
          if (relation.isBicycleRoute()) {
            found++;
          }
        }
      }
      if (sample >= 0) {
        micros[sample] = (System.nanoTime() - start) / 1e3 / rounds;
      }
    }
    Arrays.sort(micros);
    System.out.printf(
      "%d relations, %d with type=route, %d cycling routes: median %.1f us per pass over all of them (min %.1f, max %.1f)%n",
      relations.size(),
      relations.stream().filter(OsmRelation::isRoute).count(),
      found,
      micros[micros.length / 2],
      micros[0],
      micros[micros.length - 1]
    );
  }
}
