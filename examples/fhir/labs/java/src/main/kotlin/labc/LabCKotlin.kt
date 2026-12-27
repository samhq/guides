package labc

import ca.uhn.fhir.context.FhirContext
import org.hl7.fhir.r4.model.*

/** Lab C from the FHIR guide ("Hands-on labs: Java and Kotlin"), in Kotlin: step C6, with checks. */
fun main(args: Array<String>) {
    val base = args.firstOrNull() ?: "http://localhost:8080/fhir"

    val ctx: FhirContext = FhirContext.forR4()   // create once, share everywhere
    val client = ctx.newRestfulGenericClient(base)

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

    check(bundle.entry.any { it.resource.idElement.idPart == pid }) { "the new patient was not found" }
    println("ok   C6 create and search in Kotlin")
    println("Lab C (Kotlin) ok")
}
