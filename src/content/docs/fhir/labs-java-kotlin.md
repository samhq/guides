---
title: "Hands-on labs: Java and Kotlin with HAPI FHIR"
description: "Lab C: FHIR from Java and Kotlin with HAPI FHIR: build, parse and serialise resources, talk to a server with the generic client, and validate."
sidebar:
  order: 18
  label: "18. Labs: Java and Kotlin"
---

Part of the hands-on labs. Lab A, with curl, and Lab B, in Python, are on the previous pages. Use the same local server. Like Labs A and B, this lab runs in the guide's CI on every push: `examples/fhir/labs/java` is a Maven project with the Java steps in `LabC.java` and the Kotlin step in `LabCKotlin.kt`, each with checks. From that folder: `mvn compile exec:java -Dexec.mainClass=labc.LabC -Dexec.args=http://localhost:8080/fhir` (use `labc.LabCKotlinKt` for Kotlin).


[HAPI FHIR](https://hapifhir.io) is the most widely used FHIR library on the JVM. It provides model classes for every FHIR version, JSON and XML parsers, a REST client, a validator and a full server framework.

**C1. Dependencies** (Maven). HAPI FHIR 9.0.0 is the version this lab was tested with, and the version inside the `hapiproject/hapi:v9.0.0-1` server image:

```xml
<properties>
  <hapi.version>9.0.0</hapi.version>
</properties>
<dependencies>
  <dependency>
    <groupId>ca.uhn.hapi.fhir</groupId>
    <artifactId>hapi-fhir-structures-r4</artifactId>
    <version>${hapi.version}</version>
  </dependency>
  <dependency>
    <groupId>ca.uhn.hapi.fhir</groupId>
    <artifactId>hapi-fhir-client</artifactId>
    <version>${hapi.version}</version>
  </dependency>
  <!-- only needed for validation -->
  <dependency>
    <groupId>ca.uhn.hapi.fhir</groupId>
    <artifactId>hapi-fhir-validation</artifactId>
    <version>${hapi.version}</version>
  </dependency>
  <dependency>
    <groupId>ca.uhn.hapi.fhir</groupId>
    <artifactId>hapi-fhir-validation-resources-r4</artifactId>
    <version>${hapi.version}</version>
  </dependency>
  <dependency>
    <groupId>ca.uhn.hapi.fhir</groupId>
    <artifactId>hapi-fhir-caching-caffeine</artifactId>
    <version>${hapi.version}</version>
  </dependency>
</dependencies>
```

In Gradle, use the same coordinates, for example `implementation("ca.uhn.hapi.fhir:hapi-fhir-structures-r4:9.0.0")`.

**C2. The FhirContext.** Everything starts from a `FhirContext` for one FHIR version. Creating it is expensive, because it scans the model classes. Create **one** per application and reuse it; it is thread-safe.

```java
import ca.uhn.fhir.context.FhirContext;

FhirContext ctx = FhirContext.forR4();
```

**C3. Build, parse and serialise resources (Java).**

```java
import ca.uhn.fhir.parser.IParser;
import org.hl7.fhir.r4.model.*;

Patient p = new Patient();
p.addIdentifier().setSystem("http://example.org/yourname/id").setValue("P-0003");
p.addName().setFamily("Rahman").addGiven("Amina");
p.setGender(Enumerations.AdministrativeGender.FEMALE);
p.setBirthDateElement(new DateType("1988-04-12"));

IParser json = ctx.newJsonParser().setPrettyPrint(true);
String text = json.encodeResourceToString(p);
Patient back = json.parseResource(Patient.class, text);
```

**C4. Talk to a server with the generic client (Java).**

```java
import ca.uhn.fhir.rest.api.MethodOutcome;
import ca.uhn.fhir.rest.client.api.IGenericClient;
import java.math.BigDecimal;

IGenericClient client = ctx.newRestfulGenericClient("http://localhost:8080/fhir");

// Conditional create: only if no patient has this identifier
MethodOutcome outcome = client.create()
    .resource(p)
    .conditional()
    .where(Patient.IDENTIFIER.exactly()
        .systemAndIdentifier("http://example.org/yourname/id", "P-0003"))
    .execute();
String pid = outcome.getId().getIdPart();

// Read
Patient read = client.read().resource(Patient.class).withId(pid).execute();

// Add an HbA1c result
Observation hba1c = new Observation();
hba1c.setStatus(Observation.ObservationStatus.FINAL);
hba1c.getCode().addCoding().setSystem("http://loinc.org").setCode("4548-4");
hba1c.setSubject(new Reference("Patient/" + pid));
hba1c.setValue(new Quantity().setValue(new BigDecimal("7.2")).setUnit("%")
    .setSystem("http://unitsofmeasure.org").setCode("%"));
client.create().resource(hba1c).execute();

// Search, with paging
Bundle page = client.search()
    .forResource(Observation.class)
    .where(Observation.SUBJECT.hasId("Patient/" + pid))
    .and(Observation.CODE.exactly().systemAndCode("http://loinc.org", "4548-4"))
    .sort().descending(Observation.DATE)
    .count(50)
    .returnBundle(Bundle.class)
    .execute();

while (true) {
  for (Bundle.BundleEntryComponent e : page.getEntry()) {
    Observation o = (Observation) e.getResource();
    System.out.println(o.getIdElement().getIdPart() + " " + o.getValueQuantity().getValue());
  }
  if (page.getLink(Bundle.LINK_NEXT) == null) break;
  page = client.loadPage().next(page).execute();
}

// Transaction
Bundle tx = new Bundle();
tx.setType(Bundle.BundleType.TRANSACTION);
tx.addEntry()
    .setFullUrl("urn:uuid:" + java.util.UUID.randomUUID())
    .setResource(new Patient().addName(new HumanName().setFamily("Khan")))
    .getRequest().setMethod(Bundle.HTTPVerb.POST).setUrl("Patient");
Bundle response = client.transaction().withBundle(tx).execute();
```

`getValueQuantity()` throws an exception if the value is not a Quantity. In real code check `o.hasValueQuantity()` first. Choice types are where HAPI is strictest.

**C5. Validate against the base spec (Java).**

```java
import ca.uhn.fhir.context.support.DefaultProfileValidationSupport;
import ca.uhn.fhir.validation.FhirValidator;
import ca.uhn.fhir.validation.ValidationResult;
import org.hl7.fhir.common.hapi.validation.support.CommonCodeSystemsTerminologyService;
import org.hl7.fhir.common.hapi.validation.support.InMemoryTerminologyServerValidationSupport;
import org.hl7.fhir.common.hapi.validation.support.ValidationSupportChain;
import org.hl7.fhir.common.hapi.validation.validator.FhirInstanceValidator;

ValidationSupportChain support = new ValidationSupportChain(
    new DefaultProfileValidationSupport(ctx),
    new InMemoryTerminologyServerValidationSupport(ctx),
    new CommonCodeSystemsTerminologyService(ctx));

FhirValidator validator = ctx.newValidator();
validator.registerValidatorModule(new FhirInstanceValidator(support));

ValidationResult result = validator.validateWithResult(p);
result.getMessages().forEach(m ->
    System.out.println(m.getSeverity() + " " + m.getLocationString() + " " + m.getMessage()));
```

The patient from C3 has no errors. To see the validator catch one, give a patient a contact with only a relationship, `bad.addContact().addRelationship().setText("Sister")`: the base specification's rule *pat-1* requires a contact to have a name, telecom, address or organisation, and the validator reports `pat-1` as an error.

To validate against an IG’s profiles, add an `NpmPackageValidationSupport` that loads the IG package to the chain. Then ask for the profile URL in `meta.profile` or through the validator options.

**C6. The same in Kotlin.** HAPI is a Java library, so Kotlin uses it directly:

```kotlin
import ca.uhn.fhir.context.FhirContext
import org.hl7.fhir.r4.model.*

val ctx: FhirContext = FhirContext.forR4()   // create once, share everywhere
val client = ctx.newRestfulGenericClient("http://localhost:8080/fhir")

val patient = Patient().apply {
    addIdentifier().setSystem("http://example.org/yourname/id").setValue("P-0004")
    addName().setFamily("Rahman").addGiven("Amina")
    gender = Enumerations.AdministrativeGender.FEMALE
    birthDateElement = DateType("1988-04-12")
}

val pid = client.create().resource(patient).execute().id.idPart

val bundle = client.search<Bundle>()
    .forResource(Patient::class.java)
    .where(Patient.FAMILY.matches().value("Rahman"))
    .returnBundle(Bundle::class.java)
    .execute()

bundle.entry
    .map { it.resource as Patient }
    .forEach { println("${it.idElement.idPart} ${it.nameFirstRep.nameAsSingleString}") }

println(ctx.newJsonParser().setPrettyPrint(true).encodeResourceToString(patient))
```

If you target Android, iOS or other Kotlin Multiplatform platforms, HAPI is not an option outside the JVM. Look at multiplatform FHIR model libraries instead, such as Google’s open-source `kotlin-fhir` family. Check their maturity before committing, because that space is younger than HAPI.
