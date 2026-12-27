package labc;

import ca.uhn.fhir.context.FhirContext;
import ca.uhn.fhir.context.support.DefaultProfileValidationSupport;
import ca.uhn.fhir.parser.IParser;
import ca.uhn.fhir.rest.api.MethodOutcome;
import ca.uhn.fhir.rest.client.api.IGenericClient;
import ca.uhn.fhir.validation.FhirValidator;
import ca.uhn.fhir.validation.ResultSeverityEnum;
import ca.uhn.fhir.validation.ValidationResult;
import java.math.BigDecimal;
import org.hl7.fhir.common.hapi.validation.support.CommonCodeSystemsTerminologyService;
import org.hl7.fhir.common.hapi.validation.support.InMemoryTerminologyServerValidationSupport;
import org.hl7.fhir.common.hapi.validation.support.ValidationSupportChain;
import org.hl7.fhir.common.hapi.validation.validator.FhirInstanceValidator;
import org.hl7.fhir.r4.model.*;

/** Lab C from the FHIR guide ("Hands-on labs: Java and Kotlin"), in Java: steps C2 to C5, with checks. */
public class LabC {

  static void check(String name, boolean ok) {
    System.out.println((ok ? "ok   " : "FAIL ") + name);
    if (!ok) throw new AssertionError(name);
  }

  public static void main(String[] args) {
    String base = args.length > 0 ? args[0] : "http://localhost:8080/fhir";

    // C2. One FhirContext per application
    FhirContext ctx = FhirContext.forR4();

    // C3. Build, parse and serialise resources
    Patient p = new Patient();
    p.addIdentifier().setSystem("http://example.org/yourname/id").setValue("P-0003");
    p.addName().setFamily("Rahman").addGiven("Amina");
    p.setGender(Enumerations.AdministrativeGender.FEMALE);
    p.setBirthDateElement(new DateType("1988-04-12"));

    IParser json = ctx.newJsonParser().setPrettyPrint(true);
    String text = json.encodeResourceToString(p);
    Patient back = json.parseResource(Patient.class, text);
    check("C3 round trip keeps the name", back.getNameFirstRep().getFamily().equals("Rahman"));

    // C4. Talk to a server with the generic client
    IGenericClient client = ctx.newRestfulGenericClient(base);

    // Conditional create: only if no patient has this identifier
    MethodOutcome outcome = client.create()
        .resource(p)
        .conditional()
        .where(Patient.IDENTIFIER.exactly()
            .systemAndIdentifier("http://example.org/yourname/id", "P-0003"))
        .execute();
    String pid = outcome.getId().getIdPart();
    check("C4 conditional create returns an id", pid != null && !pid.isEmpty());

    // Read
    Patient read = client.read().resource(Patient.class).withId(pid).execute();
    check("C4 read", read.getNameFirstRep().getGivenAsSingleString().equals("Amina"));

    // Add an HbA1c result
    Observation hba1c = new Observation();
    hba1c.setStatus(Observation.ObservationStatus.FINAL);
    hba1c.getCode().addCoding().setSystem("http://loinc.org").setCode("4548-4");
    hba1c.setSubject(new Reference("Patient/" + pid));
    hba1c.setValue(new Quantity().setValue(new BigDecimal("7.2")).setUnit("%")
        .setSystem("http://unitsofmeasure.org").setCode("%"));
    String oid = client.create().resource(hba1c).execute().getId().getIdPart();

    // Search, with paging
    Bundle page = client.search()
        .forResource(Observation.class)
        .where(Observation.SUBJECT.hasId("Patient/" + pid))
        .and(Observation.CODE.exactly().systemAndCode("http://loinc.org", "4548-4"))
        .and(Observation.STATUS.exactly().codes("final", "amended", "corrected"))
        .sort().descending(Observation.DATE)
        .count(50)
        .returnBundle(Bundle.class)
        .execute();

    int found = 0;
    while (true) {
      for (Bundle.BundleEntryComponent e : page.getEntry()) {
        Observation o = (Observation) e.getResource();
        System.out.println(o.getIdElement().getIdPart() + " " + o.getValueQuantity().getValue());
        if (o.getIdElement().getIdPart().equals(oid)) found++;  // ours, among any from earlier runs
      }
      if (page.getLink(Bundle.LINK_NEXT) == null) break;
      page = client.loadPage().next(page).execute();
    }
    check("C4 search finds the HbA1c result", found == 1);

    // Transaction
    Bundle tx = new Bundle();
    tx.setType(Bundle.BundleType.TRANSACTION);
    tx.addEntry()
        .setFullUrl("urn:uuid:" + java.util.UUID.randomUUID())
        .setResource(new Patient().addName(new HumanName().setFamily("Khan")))
        .getRequest().setMethod(Bundle.HTTPVerb.POST).setUrl("Patient");
    Bundle response = client.transaction().withBundle(tx).execute();
    check("C4 transaction", response.getEntryFirstRep().getResponse().getStatus().startsWith("201"));

    // C5. Validate against the base spec
    ValidationSupportChain support = new ValidationSupportChain(
        new DefaultProfileValidationSupport(ctx),
        new InMemoryTerminologyServerValidationSupport(ctx),
        new CommonCodeSystemsTerminologyService(ctx));

    FhirValidator validator = ctx.newValidator();
    validator.registerValidatorModule(new FhirInstanceValidator(support));

    ValidationResult result = validator.validateWithResult(p);
    result.getMessages().forEach(m ->
        System.out.println(m.getSeverity() + " " + m.getLocationString() + " " + m.getMessage()));
    check("C5 the patient has no validation errors", result.getMessages().stream()
        .noneMatch(m -> m.getSeverity() == ResultSeverityEnum.ERROR || m.getSeverity() == ResultSeverityEnum.FATAL));

    Patient bad = new Patient();
    bad.addContact().addRelationship().setText("Sister");  // no name, phone, address or organisation: rule pat-1
    ValidationResult badResult = validator.validateWithResult(bad);
    check("C5 an empty contact is an error (pat-1)", badResult.getMessages().stream()
        .anyMatch(m -> m.getSeverity() == ResultSeverityEnum.ERROR && m.getMessage().contains("pat-1")));
    System.out.println("Lab C (Java) ok");
  }
}
