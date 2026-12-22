package org.opentripplanner.osm.model;

import java.util.Collections;
import java.util.List;
import java.util.Map;
import java.util.Set;
import org.opentripplanner.osm.OsmProvider;

public class OsmRelation extends OsmEntity {

  /** The networks of cycling routes, see https://wiki.openstreetmap.org/wiki/Key:network */
  private static final Set<String> BICYCLE_NETWORKS = Set.of("icn", "ncn", "rcn", "lcn");

  private final List<OsmRelationMember> members;

  OsmRelation(
    long id,
    Map<String, String> tags,
    OsmProvider osmProvider,
    List<OsmRelationMember> members
  ) {
    super(id, tags, osmProvider);
    this.members = Collections.unmodifiableList(members);
  }

  public static OsmRelationBuilder of() {
    return new OsmRelationBuilder();
  }

  public OsmRelationBuilder copy() {
    return new OsmRelationBuilder(this);
  }

  public List<OsmRelationMember> getMembers() {
    return members;
  }

  public String toString() {
    return "osm relation " + id;
  }

  @Override
  public String url() {
    return String.format("https://www.openstreetmap.org/relation/%d", getId());
  }

  /**
   * Whether this is a route for bicycles. It may be shared with other modes, for example
   * {@code route=bicycle;foot}.
   */
  public boolean isBicycleRoute() {
    return (
      isRoute() &&
      (isTag("route", "bicycle") ||
        (isList("route") && getMultiTagValues(Set.of("route")).contains("bicycle")))
    );
  }

  /**
   * The networks this bicycle route belongs to. A route without a network is treated like a local
   * one, {@code lcn}.
   * <p>
   * A route that is shared with other modes may list their networks too, for example
   * {@code network=rcn;rwn}. Only the cycling networks of such a list are returned.
   */
  public Set<String> bicycleNetworks() {
    // the only network of a route that is just for bicycles is used as it is
    if (isTag("route", "bicycle") && !isList("network")) {
      return Set.of(getTagOpt("network").orElse("lcn"));
    }
    var networks = getMultiTagValues(Set.of("network"));
    networks.retainAll(BICYCLE_NETWORKS);
    return networks.isEmpty() ? Set.of("lcn") : networks;
  }

  public boolean isRoute() {
    return isType("route");
  }

  public boolean isRoadRoute() {
    return isRoute() && isTag("route", "road");
  }

  public boolean isRestriction() {
    return isType("restriction");
  }

  public boolean isPublicTransport() {
    return isType("public_transport");
  }

  public boolean isMultiPolygon() {
    return isType("multipolygon");
  }

  public boolean isStopArea() {
    return isPublicTransport() && isTag("public_transport", "stop_area");
  }

  private boolean isType(String type) {
    return isTag("type", type);
  }

  /** Whether the value of the tag is a list like {@code bicycle;foot}. */
  private boolean isList(String tag) {
    var value = getTag(tag);
    return value != null && value.contains(";");
  }
}
