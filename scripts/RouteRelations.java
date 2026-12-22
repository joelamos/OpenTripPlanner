import java.io.File;
import java.lang.management.ManagementFactory;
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
 * Measure what OpenTripPlanner does with the route relations of an extract: add all of them to an
 * empty OsmDatabase and process them. That includes every call of the changed methods. The database
 * has no ways, so setting tags on the member ways isn't included.
 *
 *   java -cp otp-shaded.jar RouteRelations.java extract.osm.pbf
 */
class RouteRelations {

  public static void main(String[] args) {
    List<OsmRelation> routes = new ArrayList<>();
    new DefaultOsmProvider(new File(args[0]), false).readOsm(
      new OsmDatabase(DataImportIssueStore.NOOP) {
        @Override
        public void addRelation(OsmRelation relation) {
          if (relation.isRoute()) {
            routes.add(relation);
          }
        }

        @Override
        public void addWay(OsmWay way) {}

        @Override
        public void addNode(OsmNode node) {}
      }
    );
    int rounds = 20;
    for (int i = 0; i < 20 * rounds; i++) {
      process(routes);
    }
    double[] millis = new double[41];
    for (int sample = 0; sample < millis.length; sample++) {
      long start = System.nanoTime();
      for (int i = 0; i < rounds; i++) {
        process(routes);
      }
      millis[sample] = (System.nanoTime() - start) / 1e6 / rounds;
    }
    Arrays.sort(millis);
    var threads = (com.sun.management.ThreadMXBean) ManagementFactory.getThreadMXBean();
    long before = threads.getCurrentThreadAllocatedBytes();
    process(routes);
    long allocated = threads.getCurrentThreadAllocatedBytes() - before;
    System.out.printf(
      "%d route relations, %d for bicycles: median %.2f ms (%.2f to %.2f), %.2f MB allocated%n",
      routes.size(),
      routes.stream().filter(OsmRelation::isBicycleRoute).count(),
      millis[millis.length / 2],
      millis[0],
      millis[millis.length - 1],
      allocated / 1e6
    );
  }

  private static void process(List<OsmRelation> routes) {
    var osmdb = new OsmDatabase(DataImportIssueStore.NOOP);
    routes.forEach(osmdb::addRelation);
    osmdb.postLoad();
  }
}
